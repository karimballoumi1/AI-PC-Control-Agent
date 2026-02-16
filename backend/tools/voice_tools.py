"""
Voice Tools — Speech-to-text (STT) and text-to-speech (TTS).
Uses Vosk for offline STT and pyttsx3 for TTS.
"""

import os
import json
import wave
import tempfile
import base64
from pathlib import Path
from typing import Optional

import structlog

from backend.config import VOSK_MODEL_PATH, WORKSPACE_DIR

logger = structlog.get_logger(__name__)

# Lazy-loaded instances
_vosk_model = None
_tts_engine = None


def _get_vosk_model():
    """Lazily load Vosk speech recognition model."""
    global _vosk_model

    if _vosk_model is None:
        try:
            from vosk import Model, SetLogLevel
            SetLogLevel(-1)  # Suppress Vosk logs

            model_path = VOSK_MODEL_PATH
            if not Path(model_path).exists():
                raise FileNotFoundError(
                    f"Vosk model not found at {model_path}. "
                    "Download from https://alphacephei.com/vosk/models"
                )

            _vosk_model = Model(model_path)
            logger.info("vosk_model_loaded", path=model_path)

        except ImportError:
            raise RuntimeError("Vosk not installed. Install with: pip install vosk")

    return _vosk_model


def _get_tts_engine():
    """Lazily initialize pyttsx3 TTS engine."""
    global _tts_engine

    if _tts_engine is None:
        try:
            import pyttsx3
            _tts_engine = pyttsx3.init()
            _tts_engine.setProperty("rate", 175)  # Words per minute
            _tts_engine.setProperty("volume", 0.9)

            # Try to use a natural voice
            voices = _tts_engine.getProperty("voices")
            for voice in voices:
                if "english" in voice.name.lower() or "david" in voice.name.lower():
                    _tts_engine.setProperty("voice", voice.id)
                    break

            logger.info("tts_engine_initialized")

        except ImportError:
            raise RuntimeError("pyttsx3 not installed. Install with: pip install pyttsx3")

    return _tts_engine


def speech_to_text(audio_data: Optional[str] = None, audio_path: Optional[str] = None) -> dict:
    """
    Convert speech audio to text.
    Accepts base64-encoded audio data or a file path.
    """
    from vosk import KaldiRecognizer

    model = _get_vosk_model()

    # Handle audio input
    if audio_data:
        # Decode base64 audio
        audio_bytes = base64.b64decode(audio_data)
        temp_path = os.path.join(tempfile.gettempdir(), "stt_input.wav")
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)
        audio_path = temp_path
    elif audio_path:
        if not Path(audio_path).exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
    else:
        # Record from microphone
        return _record_and_transcribe(model)

    # Process WAV file
    wf = wave.open(audio_path, "rb")
    if wf.getnchannels() != 1 or wf.getsampwidth() != 2:
        raise ValueError("Audio must be mono 16-bit PCM WAV")

    rec = KaldiRecognizer(model, wf.getframerate())
    rec.SetWords(True)

    text_parts = []
    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text_parts.append(result.get("text", ""))

    final = json.loads(rec.FinalResult())
    text_parts.append(final.get("text", ""))

    full_text = " ".join(t for t in text_parts if t).strip()

    logger.info("speech_to_text_complete", text_length=len(full_text))

    return {
        "status": "transcribed",
        "text": full_text,
        "word_count": len(full_text.split()),
    }


def _record_and_transcribe(model, duration: int = 5) -> dict:
    """Record from microphone and transcribe."""
    import sounddevice as sd
    import numpy as np
    from vosk import KaldiRecognizer

    sample_rate = 16000
    logger.info("recording_audio", duration=duration)

    # Record audio
    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
    )
    sd.wait()  # Wait for recording to finish

    # Process with Vosk
    rec = KaldiRecognizer(model, sample_rate)
    rec.SetWords(True)

    # Feed audio in chunks
    chunk_size = 4000
    audio_bytes = audio.tobytes()
    text_parts = []

    for i in range(0, len(audio_bytes), chunk_size * 2):
        data = audio_bytes[i : i + chunk_size * 2]
        if rec.AcceptWaveform(data):
            result = json.loads(rec.Result())
            text_parts.append(result.get("text", ""))

    final = json.loads(rec.FinalResult())
    text_parts.append(final.get("text", ""))

    full_text = " ".join(t for t in text_parts if t).strip()

    logger.info("recording_transcribed", text_length=len(full_text))

    return {
        "status": "transcribed",
        "text": full_text,
        "word_count": len(full_text.split()),
        "duration_s": duration,
    }


def text_to_speech(text: str, save_path: Optional[str] = None) -> dict:
    """
    Convert text to speech.
    Speaks the text aloud and optionally saves to file.
    """
    engine = _get_tts_engine()

    logger.info("text_to_speech", text_length=len(text))

    if save_path:
        # Save to file
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        engine.save_to_file(text, save_path)
        engine.runAndWait()

        return {
            "status": "saved",
            "text": text[:100] + "..." if len(text) > 100 else text,
            "path": save_path,
        }
    else:
        # Speak aloud
        engine.say(text)
        engine.runAndWait()

        return {
            "status": "spoken",
            "text": text[:100] + "..." if len(text) > 100 else text,
        }


def register_voice_tools(registry):
    """Register all voice tools with the tool registry."""
    registry.register(
        name="speech_to_text",
        handler=speech_to_text,
        description="Convert speech to text (from audio data, file, or microphone)",
        parameters={
            "audio_data": "string (optional, base64 encoded audio)",
            "audio_path": "string (optional, path to WAV file)",
        },
    )
    registry.register(
        name="text_to_speech",
        handler=text_to_speech,
        description="Convert text to speech (speak aloud or save to file)",
        parameters={
            "text": "string (text to speak)",
            "save_path": "string (optional, path to save audio file)",
        },
    )
