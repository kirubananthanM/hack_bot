from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time
import re

def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def debug_site(driver, name, url):
    print(f"\n{'='*50}")
    print(f"SITE: {name}")
    print(f"URL: {url}")
    print("="*50)

    driver.get(url)
    time.sleep(5)

    page_text   = driver.find_element(By.TAG_NAME, "body").text
    page_source = driver.page_source

    print(f"Page size: {len(page_source)}")
    print(f"\n--- PAGE TEXT (first 2000 chars) ---")
    print(page_text[:2000])

    print(f"\n--- DATE PATTERNS IN TEXT ---")
    patterns = [
        r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',
        r'\w+ \d{1,2},?\s*\d{4}',
        r'\d{1,2}\s+\w+\s+\d{4}',
        r'\d{1,2}/\d{1,2}/\d{4}',
    ]
    for p in patterns:
        found = re.findall(p, page_text)[:5]
        if found:
            print(f"  {p}: {found}")

    print(f"\n--- ISO DATES IN HTML ---")
    iso = re.findall(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', page_source)
    print(f"  ISO dates: {list(set(iso))[:10]}")

    starts = re.findall(r'start[s_]*[_at":\s]+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})', page_source)
    ends   = re.findall(r'end[s_]*[_at":\s]+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})', page_source)
    print(f"  starts: {starts[:5]}")
    print(f"  ends:   {ends[:5]}")

driver = get_driver()

# Test one URL from each site
debug_site(driver, "HackerEarth", "https://www.hackerearth.com/challenges/hackathon/the-big-code/")
debug_site(driver, "Unstop",      "https://unstop.com/hackathons?location=india")
debug_site(driver, "Devpost",     "https://devpost.com/hackathons?status[]=open")
debug_site(driver, "MLH",         "https://mlh.io/seasons/2026/events")

driver.quit()
print("\nDone!")