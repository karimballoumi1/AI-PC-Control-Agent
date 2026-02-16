"""
Browser Automation Tools — Playwright-based web automation.
Handles page navigation, form filling, clicking, uploading, and posting.
"""

import asyncio
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)

# Playwright browser instance
_playwright = None
_browser = None
_context = None
_page = None


async def init_browser():
    """Initialize Playwright and browser context. Called from FastAPI lifespan."""
    global _playwright, _browser, _context, _page
    
    if _playwright is None:
        from playwright.async_api import async_playwright
        _playwright = await async_playwright().start()
        
    if _browser is None:
        _browser = await _playwright.chromium.launch(
            headless=False,
            args=["--disable-gpu", "--no-sandbox"],
        )
        _context = await _browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        _page = await _context.new_page()
        logger.info("browser_initialized")
    
    return _page


async def _ensure_browser():
    """Ensure the browser is ready for use."""
    if _page is None:
        return await init_browser()
    return _page


async def open_url(url: str) -> dict:
    """
    Navigate to a URL and wait for page load.
    Takes a screenshot as fallback for verification.
    """
    page = await _ensure_browser()

    logger.info("navigating", url=url)
    response = await page.goto(url, wait_until="domcontentloaded", timeout=30000)

    # Wait for network to settle
    try:
        await page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        logger.warning("network_idle_timeout", url=url)

    title = await page.title()
    current_url = page.url

    return {
        "status": "navigated",
        "url": current_url,
        "title": title,
        "status_code": response.status if response else None,
    }


async def fill_form(selector: str, value: str) -> dict:
    """
    Fill a form field identified by CSS selector.
    Waits for the element to be visible before filling.
    """
    page = await _ensure_browser()

    logger.info("filling_form", selector=selector, value_length=len(value))

    try:
        # Wait for element
        await page.wait_for_selector(selector, state="visible", timeout=10000)
        await page.fill(selector, value)

        return {
            "status": "filled",
            "selector": selector,
            "value_length": len(value),
        }

    except Exception as e:
        # Screenshot fallback
        screenshot_path = await _take_screenshot("fill_form_error")
        raise RuntimeError(
            f"Could not fill form element '{selector}': {e}. "
            f"Screenshot saved to {screenshot_path}"
        )


async def click_element(selector: str) -> dict:
    """
    Click an element identified by CSS selector.
    Waits for element to be clickable.
    """
    page = await _ensure_browser()

    logger.info("clicking", selector=selector)

    try:
        await page.wait_for_selector(selector, state="visible", timeout=10000)
        await page.click(selector)

        # Wait for any navigation or dynamic content
        await asyncio.sleep(1)

        return {
            "status": "clicked",
            "selector": selector,
            "current_url": page.url,
        }

    except Exception as e:
        screenshot_path = await _take_screenshot("click_error")
        raise RuntimeError(
            f"Could not click element '{selector}': {e}. "
            f"Screenshot saved to {screenshot_path}"
        )


async def upload_file(path: str, selector: str = 'input[type="file"]') -> dict:
    """
    Upload a file to a file input element.
    """
    page = await _ensure_browser()

    logger.info("uploading_file", path=path, selector=selector)

    try:
        file_input = await page.wait_for_selector(selector, timeout=10000)
        await file_input.set_input_files(path)

        return {
            "status": "uploaded",
            "file_path": path,
            "selector": selector,
        }

    except Exception as e:
        raise RuntimeError(f"Could not upload file: {e}")


async def post_content(text: str, media_path: Optional[str] = None) -> dict:
    """
    Post content to the current page (social media, etc.).
    This is a high-level action that attempts to find post/compose elements.

    NOTE: This is classified as CRITICAL and requires user approval.
    """
    page = await _ensure_browser()
    current_url = page.url

    logger.info("posting_content", url=current_url, has_media=media_path is not None)

    # Detect platform and use appropriate selectors
    post_selectors = {
        "facebook.com": {
            "compose": '[aria-label="Create a post"], [data-testid="composer"]',
            "text_area": '[contenteditable="true"]',
            "submit": '[aria-label="Post"], [data-testid="post-button"]',
        },
        "twitter.com": {
            "compose": '[data-testid="tweetTextarea_0"]',
            "text_area": '[data-testid="tweetTextarea_0"]',
            "submit": '[data-testid="tweetButtonInline"]',
        },
        "x.com": {
            "compose": '[data-testid="tweetTextarea_0"]',
            "text_area": '[data-testid="tweetTextarea_0"]',
            "submit": '[data-testid="tweetButtonInline"]',
        },
    }

    # Find matching platform
    platform_selectors = None
    for domain, selectors in post_selectors.items():
        if domain in current_url:
            platform_selectors = selectors
            break

    if not platform_selectors:
        raise RuntimeError(
            f"Unsupported platform for posting: {current_url}. "
            "Navigate to a supported platform first."
        )

    try:
        # Click compose area
        await page.click(platform_selectors["compose"])
        await asyncio.sleep(1)

        # Type content
        await page.fill(platform_selectors["text_area"], text)
        await asyncio.sleep(0.5)

        # Upload media if provided
        if media_path:
            file_inputs = await page.query_selector_all('input[type="file"]')
            if file_inputs:
                await file_inputs[0].set_input_files(media_path)
                await asyncio.sleep(2)  # Wait for upload

        # Take screenshot BEFORE posting for confirmation
        screenshot_path = await _take_screenshot("pre_post_preview")

        return {
            "status": "ready_to_post",
            "platform": current_url,
            "content_length": len(text),
            "has_media": media_path is not None,
            "preview_screenshot": screenshot_path,
            "submit_selector": platform_selectors["submit"],
            "note": "Content prepared. Call click_element with submit selector to post.",
        }

    except Exception as e:
        screenshot_path = await _take_screenshot("post_error")
        raise RuntimeError(f"Failed to prepare post: {e}")


async def _take_screenshot(name: str = "screenshot") -> str:
    """Take a screenshot of the current page."""
    from backend.config import WORKSPACE_DIR

    page = await _ensure_browser()
    path = str(WORKSPACE_DIR / f"screenshots/{name}.png")

    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)

    await page.screenshot(path=path, full_page=False)
    logger.info("screenshot_taken", path=path)
    return path


async def close_browser():
    """Clean up browser resources."""
    global _playwright, _browser, _context, _page
    if _browser:
        await _browser.close()
        _browser = None
    if _playwright:
        await _playwright.stop()
        _playwright = None
    _context = None
    _page = None
    logger.info("browser_closed")


def register_browser_tools(registry):
    """Register all browser tools with the tool registry."""
    registry.register(
        name="open_url",
        handler=open_url,
        description="Navigate to a URL in the browser",
        parameters={"url": "string (URL to navigate to)"},
    )
    registry.register(
        name="fill_form",
        handler=fill_form,
        description="Fill a form field with a value",
        parameters={
            "selector": "string (CSS selector)",
            "value": "string (value to fill)",
        },
    )
    registry.register(
        name="click_element",
        handler=click_element,
        description="Click a page element",
        parameters={"selector": "string (CSS selector)"},
    )
    registry.register(
        name="upload_file",
        handler=upload_file,
        description="Upload a file to a file input",
        parameters={
            "path": "string (file path to upload)",
            "selector": "string (CSS selector, default: input[type=file])",
        },
    )
    registry.register(
        name="post_content",
        handler=post_content,
        description="Post text/media content to social media",
        parameters={
            "text": "string (post content)",
            "media_path": "string (optional media file path)",
        },
    )
