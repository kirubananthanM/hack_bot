import sys
import os
import time
import re
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from backend.db import save_hackathon
from scraper_utils import (
    extract_city, is_south_india,
    extract_devpost_dates, extract_dates_from_html,
    extract_description
)

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def is_real_hackathon_url(url):
    """Filter out navigation and non-hackathon pages."""
    skip = [
        "secure.devpost.com", "info.devpost.com",
        "help.devpost.com", "/login", "/register",
        "/users/", "ref_content", "ref_feature",
        "ref_medium", "/blog", "/guides",
        "devpost.com/software", "devpost.com/post",
        "devpost.com/settings", "devpost.com/hackathons",
        "devpost.com/#"
    ]
    return not any(s in url for s in skip)


def clean_name(name: str) -> str:
    """
    Clean hackathon name:
    - Remove subtitle after colon if name is too long
    - Remove trailing punctuation
    - Limit length
    """
    if not name:
        return ""

    # If name has colon and is very long, take only first part
    if ":" in name and len(name) > 80:
        name = name.split(":")[0].strip()

    # Remove trailing punctuation
    name = name.rstrip(".,;:")

    # Hard length limit
    name = name[:120]

    return name.strip()


def get_hackathon_details(driver, url):
    """
    Visit individual Devpost hackathon page and extract:
    - Name (cleaned, no subtitle)
    - Dates (format: Mar 02 - Apr 07, 2026)
    - Location and city
    - Description (markdown cleaned)
    """
    try:
        driver.get(url)
        time.sleep(5)

        page_text   = driver.find_element(By.TAG_NAME, "body").text
        page_source = driver.page_source

        # Extract dates
        dt = extract_devpost_dates(page_text)
        if not dt["start_date"] and not dt["end_date"]:
            dt = extract_dates_from_html(page_source)

        city     = extract_city(page_text)
        location = city if city != "Online" else "Online"

        # Get name from h1 first
        name = ""
        for selector in ["h1", "h2.title", ".title", ".hackathon-title"]:
            try:
                el = driver.find_element(By.CSS_SELECTOR, selector)
                name = el.text.strip()
                if name:
                    break
            except:
                continue

        # Fallback to page title
        if not name:
            try:
                title = driver.title
                name  = title.split("|")[0].split("-")[0].strip()
            except:
                pass

        # Clean the name
        name = clean_name(name)

        # Get description
        desc = extract_description(driver, [
            "#challenge-description",
            "div[class*='description']",
            "div[class*='challenge-brief']",
            "div[class*='brief']",
            "div[class*='overview']",
            "section.about",
        ])

        # Clean markdown from description
        if desc:
            desc = re.sub(r'#{1,6}\s+', '', desc)
            desc = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', desc)
            desc = re.sub(r'_{1,2}([^_]+)_{1,2}', r'\1', desc)
            desc = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', desc)
            desc = re.sub(r'\s+', ' ', desc).strip()
            desc = desc[:500]

        # Fallback description
        if not desc:
            lines = [l.strip() for l in page_text.split("\n")
                     if l.strip() and len(l.strip()) > 60
                     and not l.strip().startswith("#")
                     and not l.strip().startswith("*")]
            desc = " ".join(lines[:2])[:500]

        print(f"    Name: {name}")
        print(f"    Desc: {desc[:80]}..." if desc else "    Desc: None")
        print(f"    {dt['start_date']} {dt['start_time'] or ''} → "
              f"{dt['end_date']} {dt['end_time'] or ''} | {city}")

        return {**dt, "location": location, "city": city,
                "name": name, "description": desc}

    except Exception as e:
        print(f"    Error: {e}")
        return None


def scrape_devpost():
    print("Scraping Devpost (Selenium)...")
    driver = get_driver()
    saved  = 0

    try:
        driver.get(
            "https://devpost.com/hackathons?status[]=open&order_by=deadline"
        )
        print("Waiting for Devpost to load...")

        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "article, div.hackathons")
                )
            )
        except:
            pass

        time.sleep(5)

        for _ in range(3):
            driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight);"
            )
            time.sleep(2)

        print(f"Page title: {driver.title}")

        # Collect URLs — deduplicate properly
        all_links = driver.find_elements(By.TAG_NAME, "a")
        urls = []
        seen = set()

        for link in all_links:
            href = link.get_attribute("href")
            if not href:
                continue

            # Normalize URL — remove query params and trailing slash
            clean_href = href.split("?")[0].rstrip("/")

            if clean_href in seen:
                continue

            if (
                ".devpost.com" in clean_href and
                is_real_hackathon_url(clean_href)
            ):
                base      = clean_href.replace("https://", "").replace("http://", "")
                subdomain = base.split(".devpost.com")[0]
                # Valid subdomains have no slashes
                if subdomain and "/" not in subdomain:
                    urls.append(clean_href + "/")
                    seen.add(clean_href)

        print(f"Found {len(urls)} hackathon links on Devpost")

        for url in urls[:20]:
            try:
                print(f"\n  Scraping: {url}")
                details = get_hackathon_details(driver, url)

                if not details:
                    continue

                name      = details.get("name") or \
                            url.rstrip("/").split("/")[-1]\
                               .replace("-", " ").title()
                is_online = details["city"] == "Online"

                # Skip expired
                if details["end_date"]:
                    if details["end_date"] < date.today().isoformat():
                        print(f"    Skipped (expired)")
                        continue

                # Include online + South India hackathons
                if not is_south_india(details["city"]) and not is_online:
                    print(f"    Skipped (not South India): {details['city']}")
                    continue

                save_hackathon({
                    "name":         name,
                    "description":  details.get("description", ""),
                    "location":     details["location"],
                    "city":         details["city"],
                    "start_date":   details["start_date"],
                    "start_time":   details["start_time"],
                    "end_date":     details["end_date"],
                    "end_time":     details["end_time"],
                    "register_url": url,
                    "source":       "devpost",
                    "is_online":    is_online,
                    "timezone":     "UTC"
                })
                print(f"    Saved: {name}")
                saved += 1

            except Exception as e:
                print(f"  Error: {e}")

    except Exception as e:
        print(f"Devpost error: {e}")
    finally:
        driver.quit()

    print(f"\nDevpost done! Saved {saved}")
    return saved


if __name__ == "__main__":
    scrape_devpost()