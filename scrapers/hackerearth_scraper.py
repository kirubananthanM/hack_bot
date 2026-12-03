import sys
import os
import time
from datetime import date
from scraper_utils import extract_description

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from backend.db import save_hackathon
from scraper_utils import extract_city, is_south_india, extract_start_end

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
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
    try:
        driver.get(url)
        time.sleep(4)

        page_text = driver.find_element(By.TAG_NAME, "body").text
        dt        = extract_start_end(page_text)
        city      = extract_city(page_text)
        location  = city if city != "Online" else "Online"

        # Get name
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

        # Get description — HackerEarth specific selectors
        desc = extract_description(driver, [
            ".challenge-description",
            ".problem-statement",
            ".overview-content",
            ".hackathon-description",
            "div[class*='description']",
            "div[class*='overview']",
            ".about-section",
            "section.overview",
        ])

        print(f"    Name: {name}")
        print(f"    Desc: {desc[:80]}..." if desc else "    Desc: None")
        print(f"    {dt['start_date']} {dt['start_time'] or ''} → "
              f"{dt['end_date']} {dt['end_time'] or ''} | {city}")

        return {**dt, "location": location, "city": city,
                "name": name, "description": desc}

    except Exception as e:
        print(f"    Error: {e}")
        return None


def scrape_hackerearth():
    print("Scraping HackerEarth (Selenium)...")
    driver = get_driver()
    saved  = 0

    skip_keywords = ["login", "logout", "signup", "register", "next="]

    try:
        driver.get("https://www.hackerearth.com/challenges/hackathon/")
        print("Waiting for HackerEarth to load...")
        time.sleep(5)

        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

        all_links = driver.find_elements(
            By.CSS_SELECTOR, "a[href*='/challenges/hackathon/']"
        )

        urls = []
        seen = set()

        for link in all_links:
            href = link.get_attribute("href")
            if not href or href in seen:
                continue
            if any(k in href for k in skip_keywords):
                continue
            if href == "https://www.hackerearth.com/challenges/hackathon/":
                continue
            if "challenges/hackathon/" in href:
                urls.append(href)
                seen.add(href)

        print(f"Found {len(urls)} valid hackathon links")

        for url in urls[:20]:
            try:
                print(f"\n  Scraping: {url}")
                details = get_hackathon_details(driver, url)

                if not details:
                    continue

                name = details.get("name") or \
                       url.rstrip("/").split("/")[-1].replace("-", " ").title()

                # Skip expired
                if details["end_date"]:
                    if details["end_date"] < date.today().isoformat():
                        print(f"    Skipped (expired)")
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
                    "source":       "hackerearth",
                    "is_online":    details["city"] == "Online",
                    "timezone":     "IST"
                })
                print(f"    Saved: {name}")
                saved += 1

            except Exception as e:
                print(f"  Error: {e}")

    except Exception as e:
        print(f"HackerEarth error: {e}")
    finally:
        driver.quit()

    print(f"\nHackerEarth done! Saved {saved}")
    return saved


if __name__ == "__main__":
    scrape_hackerearth()