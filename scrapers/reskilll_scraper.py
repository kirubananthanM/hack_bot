import sys
import os
import re
import requests
from bs4 import BeautifulSoup
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from backend.db import save_hackathon
from scraper_utils import extract_city, is_south_india

BASE_URL = "https://reskilll.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept":     "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_date(date_str: str) -> str:
    """Convert YYYY-MM-DD or other formats to YYYY-MM-DD."""
    if not date_str:
        return None
    date_str = date_str.strip()
    formats  = ["%Y-%m-%d", "%d-%m-%Y", "%B %d, %Y", "%b %d, %Y"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except:
            continue
    return None


def scrape_hackathon_detail(hack_url: str) -> dict:
    """
    Visit individual hackathon page on Reskilll.
    Extract full details including location and dates.
    """
    try:
        response = requests.get(hack_url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            return {}

        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(separator="\n")

        details = {
            "start_date":  None,
            "start_time":  None,
            "end_date":    None,
            "end_time":    None,
            "location":    "Online",
            "city":        "Online",
            "description": ""
        }

        # Extract dates — Reskilll shows:
        # "Registration Start: 2026-04-09"
        # "Registration End: 2026-04-20"
        start_match = re.search(
            r'Registration\s+Start\s*:?\s*(\d{4}-\d{2}-\d{2})',
            text, re.IGNORECASE
        )
        end_match = re.search(
            r'Registration\s+End\s*:?\s*(\d{4}-\d{2}-\d{2})',
            text, re.IGNORECASE
        )

        if start_match:
            details["start_date"] = start_match.group(1)
        if end_match:
            details["end_date"] = end_match.group(1)

        # Also look for event/hackathon date (different from registration)
        event_match = re.search(
            r'(?:Event|Hackathon)\s+Date\s*:?\s*(\d{4}-\d{2}-\d{2})',
            text, re.IGNORECASE
        )
        if event_match and not details["start_date"]:
            details["start_date"] = event_match.group(1)

        # Extract location
        location_patterns = [
            r'(?:Venue|Location|Held at|Hosted at)\s*:?\s*([^\n]+)',
            r'(?:at|in)\s+([A-Z][a-zA-Z\s,]+(?:University|College|Institute|Office|Center|Centre|Hall))',
        ]
        for pat in location_patterns:
            loc_match = re.search(pat, text, re.IGNORECASE)
            if loc_match:
                loc_text = loc_match.group(1).strip()
                if len(loc_text) > 5 and len(loc_text) < 200:
                    details["location"] = loc_text
                    details["city"]     = extract_city(loc_text)
                    break

        # If no location found, check full page text for city names
        if details["city"] == "Online":
            details["city"]     = extract_city(text)
            details["location"] = details["city"] if details["city"] != "Online" else "Online"

        # Extract description — get main paragraph content
        desc_tags = soup.find_all("p")
        desc_lines = []
        for p in desc_tags:
            p_text = p.get_text(strip=True)
            if len(p_text) > 60 and "Registration" not in p_text:
                desc_lines.append(p_text)
            if len(desc_lines) >= 2:
                break
        details["description"] = " ".join(desc_lines)[:500]

        return details

    except Exception as e:
        print(f"    Detail error: {e}")
        return {}


def scrape_reskilll():
    """
    Scrape hackathons from reskilll.com/allhacks
    Uses requests + BeautifulSoup (no Selenium needed — site uses plain HTML)
    """
    print("Scraping Reskilll...")

    try:
        response = requests.get(
            f"{BASE_URL}/allhacks",
            headers=HEADERS,
            timeout=15
        )
        print(f"Reskilll status: {response.status_code}")

        if response.status_code != 200:
            print("Failed to fetch Reskilll")
            return 0

        soup  = BeautifulSoup(response.text, "html.parser")
        saved = 0
        today = date.today().isoformat()

        # Find all hackathon links on the page
        # Reskilll hackathon pages are at /hack/slug
        hack_links = soup.find_all("a", href=re.compile(r'/hack/'))

        # Deduplicate
        urls = []
        seen = set()
        for link in hack_links:
            href = link.get("href", "")
            if not href:
                continue
            # Make absolute URL
            if href.startswith("/"):
                href = BASE_URL + href
            if href not in seen:
                urls.append(href)
                seen.add(href)

        print(f"Found {len(urls)} hackathon links on Reskilll")

        # Also parse hackathon info directly from listing page
        # Each hackathon on the page has: title, description, dates
        # Find hackathon blocks — look for pattern of image + link + description
        hackathon_blocks = []

        # Try to find structured blocks
        # Reskilll uses img + a[href=/hack/] + p pattern
        all_links = soup.find_all("a", href=re.compile(r'/hack/'))
        for link in all_links:
            name = link.get_text(strip=True)
            href = link.get("href", "")
            if href.startswith("/"):
                href = BASE_URL + href
            if name and len(name) > 3:
                hackathon_blocks.append({"name": name, "url": href})

        # Deduplicate by URL
        seen_urls = set()
        unique_blocks = []
        for b in hackathon_blocks:
            if b["url"] not in seen_urls:
                unique_blocks.append(b)
                seen_urls.add(b["url"])

        print(f"Found {len(unique_blocks)} unique hackathons to process")

        for block in unique_blocks:
            try:
                name = block["name"]
                url  = block["url"]

                print(f"\n  Scraping: {url}")
                print(f"    Name: {name}")

                # Get full details from individual page
                details = scrape_hackathon_detail(url)

                start_date = details.get("start_date")
                end_date   = details.get("end_date")
                city       = details.get("city", "Online")
                location   = details.get("location", "Online")
                description= details.get("description", "")

                # Skip if registration already closed (end_date passed)
                if end_date and end_date < today:
                    print(f"    Skipped (registration closed: {end_date})")
                    continue

                # Include if South India OR online
                is_online  = city == "Online"
                south      = is_south_india(city + " " + location)

                if not south and not is_online:
                    print(f"    Skipped (not South India/Online): {city}")
                    continue

                print(f"    {start_date} → {end_date} | {city}")
                print(f"    Desc: {description[:80]}..." if description else "    Desc: None")

                save_hackathon({
                    "name":         name,
                    "description":  description,
                    "location":     location,
                    "city":         city,
                    "start_date":   start_date,
                    "start_time":   details.get("start_time"),
                    "end_date":     end_date,
                    "end_time":     details.get("end_time"),
                    "register_url": url,
                    "source":       "reskilll",
                    "is_online":    is_online,
                    "timezone":     "IST"
                })
                print(f"    Saved: {name}")
                saved += 1

            except Exception as e:
                print(f"  Error processing {block.get('name')}: {e}")

        print(f"\nReskilll done! Saved {saved}")
        return saved

    except Exception as e:
        print(f"Reskilll main error: {e}")
        return 0


if __name__ == "__main__":
    scrape_reskilll()