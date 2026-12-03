import sys
import os
import time
import re
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from backend.db import save_hackathon
from scraper_utils import (
    extract_city, is_south_india,
    extract_start_end, extract_dates_from_html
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


def get_hackathon_details(driver, url):
    """
    Visit individual Devfolio hackathon subdomain page.
    Dates are in HTML as ISO: starts_at/ends_at.
    Description from page content (skip header lines).
    """
    try:
        driver.get(url)
        time.sleep(4)

        page_text   = driver.find_element(By.TAG_NAME, "body").text
        page_source = driver.page_source

        # Extract dates from HTML source (most accurate for Devfolio)
        dt = extract_dates_from_html(page_source)
        if not dt["start_date"] and not dt["end_date"]:
            dt = extract_start_end(page_text)

        city     = extract_city(page_text)
        location = city if city != "Online" else "Online"

        # Get name from h1 or page title
        name = ""
        try:
            name = driver.find_element(By.CSS_SELECTOR, "h1").text.strip()
        except:
            pass
        if not name:
            try:
                name = driver.title.split("|")[0].strip()
            except:
                pass

        # Get description — skip Devfolio header boilerplate
        desc = ""
        skip_prefixes = [
            "RUNS FROM", "HAPPENING", "APPLICATIONS",
            "Apply now", "Home", "Blog", "OVERVIEW",
            "PRIZES", "SCHEDULE", "Find us on",
            "Available in", "Rules", "Follow",
            "Register", "Login", "Sign up",
            "KJSSE", "GajShield"
        ]

        content_lines = []
        for line in page_text.split("\n"):
            line = line.strip()
            if not line or len(line) < 40:
                continue
            if any(line.startswith(skip) for skip in skip_prefixes):
                continue
            if re.search(r'^\d+[dhm]:', line):
                continue
            if re.search(r'^\$\d+', line):
                continue
            if line == name:
                continue
            content_lines.append(line)
            if len(content_lines) >= 3:
                break

        if content_lines:
            desc = " ".join(content_lines)[:500]

        # Fallback — try meta description tag
        if not desc:
            try:
                meta = driver.find_element(
                    By.CSS_SELECTOR, "meta[name='description']"
                )
                desc = meta.get_attribute("content")[:500]
            except:
                pass

        print(f"    Name: {name}")
        print(f"    Desc: {desc[:80]}..." if desc else "    Desc: None")
        print(f"    {dt['start_date']} {dt['start_time'] or ''} → "
              f"{dt['end_date']} {dt['end_time'] or ''} | {city}")

        return {**dt, "location": location, "city": city,
                "name": name, "description": desc}

    except Exception as e:
        print(f"    Error: {e}")
        return None


def scrape_devfolio():
    print("Scraping Devfolio (Selenium)...")
    driver = get_driver()
    saved  = 0

    skip_domains = [
        "x.com", "twitter.com", "instagram.com",
        "facebook.com", "linkedin.com", "youtube.com",
        "discord.gg", "github.com", "devfolio.co/blog",
        "devfolio.co/discover", "devfolio.co/home",
        "devfolio.co/hackathons", "devfolio.co/login",
        "vercel.app", "go.phnx.in"
    ]

    skip_slugs = ["applied", "open", "past", "upcoming", "ongoing"]

    try:
        driver.get("https://devfolio.co/hackathons")
        print("Waiting for Devfolio to load...")

        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "a"))
            )
        except:
            pass

        time.sleep(8)

        for _ in range(5):
            driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight);"
            )
            time.sleep(3)

        all_links = driver.find_elements(By.TAG_NAME, "a")

        urls = []
        seen = set()

        for link in all_links:
            href = link.get_attribute("href")
            text = link.text.strip()

            if not href or href in seen:
                continue
            if any(skip in href for skip in skip_domains):
                continue

            if ".devfolio.co" in href:
                base      = href.replace("https://", "").replace("http://", "")
                subdomain = base.split(".devfolio.co")[0]

                # Must be a subdomain (no slashes in subdomain part)
                if subdomain and "/" not in subdomain:
                    slug = subdomain.lower()
                    if slug not in skip_slugs:
                        urls.append((href.split("?")[0].rstrip("/") + "/", text))
                        seen.add(href)

        print(f"Found {len(urls)} hackathon links on Devfolio")

        for url, card_name in urls[:25]:
            try:
                print(f"\n  Scraping: {url}")
                details = get_hackathon_details(driver, url)

                if not details:
                    continue

                name = (
                    details.get("name") or
                    card_name or
                    url.replace("https://", "").split(".devfolio")[0]
                       .replace("-", " ").title()
                )

                if not name or len(name) < 3:
                    continue

                # Skip expired
                if details["end_date"]:
                    if details["end_date"] < date.today().isoformat():
                        print(f"    Skipped (expired)")
                        continue

                is_online = details["city"] == "Online"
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
                    "source":       "devfolio",
                    "is_online":    is_online,
                    "timezone":     "UTC"
                })
                print(f"    Saved: {name}")
                saved += 1

            except Exception as e:
                print(f"  Error: {e}")

    except Exception as e:
        print(f"Devfolio error: {e}")
    finally:
        driver.quit()

    print(f"\nDevfolio done! Saved {saved}")
    return saved


if __name__ == "__main__":
    scrape_devfolio()