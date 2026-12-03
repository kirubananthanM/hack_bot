import sys
import os
import time
import re
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from backend.db import save_hackathon
from scraper_utils import (
    extract_city, is_south_india,
    extract_unstop_dates, extract_description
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
    Unstop stores dates as:
    Text: "06 Apr 26, 01:39 PM IST --> 19 Apr 26, 04:39 PM IST"
    HTML: ISO format "2026-04-19T16:39:00"
    We use extract_unstop_dates() which handles both.
    """
    try:
        driver.get(url)
        time.sleep(5)

        page_text   = driver.find_element(By.TAG_NAME, "body").text
        page_source = driver.page_source

        # Use Unstop specific date extractor
        dt   = extract_unstop_dates(page_text, page_source)
        city = extract_city(page_text)
        location = city if city != "Online" else "Online, India"

        # Get name
        name = ""
        try:
            name = driver.find_element(By.CSS_SELECTOR, "h1").text.strip()
        except:
            pass

        # Clean description
        # Skip "All that you need to know about X" prefix
        desc = ""
        lines = page_text.split("\n")
        skip_prefixes = [
            "All that you need to know",
            "Login", "Sign up", "Register",
            "Home", "Competitions", "Hackathons",
            "Share", "Report", "Follow",
            "Posted", "Members", "Fee",
            "Engineering Students", "Undergraduate",
            "Postgraduate", "Individual",
            "Stages", "Timeline", "Details",
            "Dates", "Deadlines", "Reviews",
            "FAQs", "Discussions", "Mains",
            "Online", "Offline"
        ]

        content_lines = []
        found_about   = False

        for line in lines:
            line = line.strip()
            if not line or len(line) < 30:
                continue
            # Start collecting after "All that you need to know about X"
            if "All that you need to know about" in line:
                found_about = True
                continue
            if not found_about:
                continue
            if any(line.startswith(skip) for skip in skip_prefixes):
                continue
            if re.search(r'^\d+\s*(days?|hours?|minutes?|left)', line, re.IGNORECASE):
                continue
            if "Read More" in line or "Contact" in line:
                break
            content_lines.append(line)
            if len(content_lines) >= 4:
                break

        desc = " ".join(content_lines)[:500]

        print(f"    Name: {name}")
        print(f"    Desc: {desc[:80]}..." if desc else "    Desc: None")
        print(f"    {dt['start_date']} {dt['start_time'] or ''} → "
              f"{dt['end_date']} {dt['end_time'] or ''} | {city}")

        return {**dt, "location": location, "city": city,
                "name": name, "description": desc}

    except Exception as e:
        print(f"    Error: {e}")
        return None


def scrape_unstop():
    print("Scraping Unstop (Selenium)...")
    driver = get_driver()
    saved  = 0

    try:
        driver.get("https://unstop.com/hackathons?location=india")
        print("Waiting for Unstop to load...")

        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "a"))
            )
        except:
            pass

        time.sleep(6)

        for _ in range(6):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

        all_links = driver.find_elements(By.TAG_NAME, "a")

        urls = []
        seen = set()

        for link in all_links:
            href = link.get_attribute("href")
            if not href or href in seen:
                continue
            if (
                "unstop.com/hackathons/" in href and
                re.search(r'\d+$', href) and
                "unstop.com/hackathons?location" not in href
            ):
                urls.append(href)
                seen.add(href)

        print(f"Found {len(urls)} hackathon links on Unstop")

        for url in urls[:20]:
            try:
                print(f"\n  Scraping: {url}")
                details = get_hackathon_details(driver, url)

                if not details:
                    continue

                name = details.get("name") or \
                       url.rstrip("/").split("/")[-1].replace("-", " ").title()

                if not name or len(name) < 3:
                    continue

                # Skip expired
                if details["end_date"]:
                    if details["end_date"] < date.today().isoformat():
                        print(f"    Skipped (expired)")
                        continue

                if not is_south_india(details["city"]):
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
                    "source":       "unstop",
                    "is_online":    details["city"] == "Online",
                    "timezone":     "IST"
                })
                print(f"    Saved: {name}")
                saved += 1

            except Exception as e:
                print(f"  Error: {e}")

    except Exception as e:
        print(f"Unstop error: {e}")
    finally:
        driver.quit()

    print(f"\nUnstop done! Saved {saved}")
    return saved


if __name__ == "__main__":
    scrape_unstop()