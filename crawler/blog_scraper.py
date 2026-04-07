import re
import httpx
from bs4 import BeautifulSoup
from crawler.utils import get_httpx_headers, polite_delay, log_error, setup_logger
from crawler.config import CRAWL_DELAY_MIN, CRAWL_DELAY_MAX

logger = setup_logger()

BODY_SELECTORS = [
    "div.se-main-container",
    "div.__se_component_area",
    "div#postViewArea",
]

DATE_SELECTORS = [
    "p.blog_date",
    "span.se_publishDate",
]

TITLE_SELECTORS = [
    "div.se-module-text span",
    "h3.se_textarea",
    "div.tit_h3",
]


def _convert_to_mobile_url(url: str) -> str:
    if "m.blog.naver.com" in url:
        return url

    match = re.search(r"blog\.naver\.com/PostView\.nhn\?.*?blogId=([^&]+).*?logNo=([^&]+)", url)
    if match:
        user = match.group(1)
        log_no = match.group(2)
        return f"https://m.blog.naver.com/{user}/{log_no}"

    match = re.search(r"blog\.naver\.com/([^/?]+)/(\d+)", url)
    if match:
        user = match.group(1)
        log_no = match.group(2)
        return f"https://m.blog.naver.com/{user}/{log_no}"

    match = re.search(r"blog\.naver\.com/PostView\.naver\?.*?blogId=([^&]+).*?logNo=([^&]+)", url)
    if match:
        user = match.group(1)
        log_no = match.group(2)
        return f"https://m.blog.naver.com/{user}/{log_no}"

    return url


def _extract_body(soup: BeautifulSoup) -> str | None:
    for selector in BODY_SELECTORS:
        elem = soup.select_one(selector)
        if elem:
            return elem.get_text(separator="\n", strip=True)
    return None


def _extract_date(soup: BeautifulSoup) -> str:
    for selector in DATE_SELECTORS:
        elem = soup.select_one(selector)
        if elem:
            return elem.get_text(strip=True)
    return ""


def _extract_title(soup: BeautifulSoup) -> str:
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return og_title["content"].strip()

    title_tag = soup.find("title")
    if title_tag:
        text = title_tag.get_text(strip=True)
        text = re.sub(r"\s*:\s*네이버 블로그$", "", text)
        return text

    for selector in TITLE_SELECTORS:
        elem = soup.select_one(selector)
        if elem:
            return elem.get_text(strip=True)
    return ""


def _clean_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", "", raw)
    text = re.sub(r"[\xa0\u200b\u200c\u200d\ufeff]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    text = text.strip()
    return text


async def scrape_blog_body(url: str) -> dict | None:
    mobile_url = _convert_to_mobile_url(url)

    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            response = await client.get(mobile_url, headers=get_httpx_headers())

            if response.status_code != 200:
                log_error(f"blog_scrape HTTP {response.status_code}: {mobile_url}")
                return None

            soup = BeautifulSoup(response.text, "lxml")

            body = _extract_body(soup)
            if not body:
                log_error(f"blog_scrape body_not_found: {mobile_url}")
                return None

            body = _clean_text(body)

            if len(body) < 50:
                log_error(f"blog_scrape body_too_short ({len(body)} chars): {mobile_url}")
                return None

            title = _extract_title(soup)
            date = _extract_date(soup)

            return {
                "url": url,
                "title": title,
                "body": body,
                "date": date,
            }

    except Exception as e:
        log_error(f"blog_scrape exception: {mobile_url} - {e}")
        return None
