import sys
import os
import time
import re
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from backend.db import save_hackathon
from scraper_utils import (
    extract_city, is_south_india,
    extract_mlh_dates, extract_dates_from_html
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


def scrape_mlh():
    print("Scraping MLH (Selenium)...")
    driver = get_driver()
    saved  = 0

    # Lines to skip when extracting name
    skip_patterns = [
        r'^(APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC|JAN|FEB|MAR)\s',
        r'^(IN-PERSON|DIGITAL|ONLINE|DIVERSITY|HIGH SCHOOL|UPCOMING)',
        r'^\d{4}$',
        r'^[A-Z]{2,3}$',  # abbreviations like GH, PE, US
        r'^(Find|Attend|Compete|Sign|Register|Learn)',
    ]

    south_india_keywords = [
        "india", "online", "chennai", "bangalore",
        "hyderabad", "worldwide", "everywhere", "virtual"
    ]

    try:
        driver.get("https://mlh.io/seasons/2026/events")
        print("Waiting for MLH to load...")

        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div[class*='card']")
                )
            )
        except:
            pass

        time.sleep(5)

        for _ in range(4):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

        print(f"Page title: {driver.title}")
        print(f"Page size: {len(driver.page_source)}")

        # Use correct selector from debug output
        cards = []
        for selector in [
            "div[class*='card']",
            "div.event",
            "li.event",
            "div[class*='event']"
        ]:
            cards = driver.find_elements(By.CSS_SELECTOR, selector)
            if cards:
                print(f"Using selector: {selector}, found {len(cards)} cards")
                break

        print(f"Found {len(cards)} event cards on MLH")

        for card in cards:
            try:
                text  = card.text.strip()
                lines = [l.strip() for l in text.split("\n") if l.strip()]

                if not lines or len(lines) < 2:
                    continue

                # Get full name — skip abbreviated and header lines
                name = ""
                for line in lines:
                    skip = False
                    for pattern in skip_patterns:
                        if re.match(pattern, line, re.IGNORECASE):
                            skip = True
                            break
                    if not skip and len(line) > 4:
                        name = line
                        break

                if not name or len(name) < 4:
                    continue

                # Find location line
                location = ""
                for line in lines[1:]:
                    if any(k in line.lower() for k in south_india_keywords):
                        location = line
                        break

                # Only include India or online events
                loc_low  = location.lower()
                is_india = any(
                    k in loc_low for k in south_india_keywords
                )

                if not is_india:
                    continue

                # Extract dates from card text
                dt = extract_mlh_dates(text)

                # Skip expired
                if dt["end_date"] and dt["end_date"] < date.today().isoformat():
                    print(f"  Skipped (expired): {name}")
                    continue

                city = extract_city(location + " " + name)

                # Get register link
                try:
                    link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
                except:
                    link = "https://mlh.io/seasons/2026/events"

                # Build description from card text
                desc_lines = []
                for line in lines:
                    skip = False
                    for pattern in skip_patterns:
                        if re.match(pattern, line, re.IGNORECASE):
                            skip = True
                            break
                    if skip or line == name or line == location:
                        continue
                    if any(k in line.lower() for k in south_india_keywords):
                        continue
                    if len(line) > 10:
                        desc_lines.append(line)
                desc = " ".join(desc_lines[:3])[:300]

                print(f"  {name} | {dt['start_date']} → {dt['end_date']} | {city}")

                save_hackathon({
                    "name":         name,
                    "description":  desc,
                    "location":     location or "Online",
                    "city":         city,
                    "start_date":   dt["start_date"],
                    "start_time":   dt["start_time"],
                    "end_date":     dt["end_date"],
                    "end_time":     dt["end_time"],
                    "register_url": link,
                    "source":       "mlh",
                    "is_online":    "online" in loc_low or
                                    "worldwide" in loc_low or
                                    "everywhere" in loc_low,
                    "timezone":     "UTC"
                })
                print(f"  Saved: {name}")
                saved += 1

            except Exception as e:
                print(f"  Skipped: {e}")

    except Exception as e:
        print(f"MLH error: {e}")
    finally:
        driver.quit()

    print(f"\nMLH done! Saved {saved}")
    return saved


if __name__ == "__main__":
    scrape_mlh()