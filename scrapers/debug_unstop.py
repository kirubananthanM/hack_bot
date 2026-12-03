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

driver = get_driver()

# ─── UNSTOP ────────────────────────────────────────────────
print("\n" + "="*50)
print("UNSTOP")
print("="*50)
driver.get("https://unstop.com/hackathons?location=india")
time.sleep(8)
for _ in range(5):
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)

all_links = driver.find_elements(By.TAG_NAME, "a")
print(f"Total links: {len(all_links)}")
print("Sample links:")
count = 0
for link in all_links:
    href = link.get_attribute("href")
    text = link.text.strip()[:40]
    if href and "unstop.com" in href and count < 20:
        print(f"  {repr(text):35s} -> {href}")
        count += 1

# ─── DEVPOST ───────────────────────────────────────────────
print("\n" + "="*50)
print("DEVPOST")
print("="*50)
driver.get("https://devpost.com/hackathons?status[]=open&order_by=deadline")
time.sleep(8)
for _ in range(3):
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)

all_links = driver.find_elements(By.TAG_NAME, "a")
print(f"Total links: {len(all_links)}")
print("Sample links:")
count = 0
for link in all_links:
    href = link.get_attribute("href")
    text = link.text.strip()[:40]
    if href and "devpost.com" in href and count < 20:
        print(f"  {repr(text):35s} -> {href}")
        count += 1

# ─── MLH ───────────────────────────────────────────────────
print("\n" + "="*50)
print("MLH")
print("="*50)
driver.get("https://mlh.io/seasons/2026/events")
time.sleep(8)
for _ in range(4):
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(2)

# Print page structure
print(f"Page size: {len(driver.page_source)}")
print(f"Page title: {driver.title}")

# Try to find cards with different selectors
selectors = [
    "div.event", "li.event", "div[class*='event']",
    "article", "div[class*='hackathon']",
    "div[class*='card']", "section", "li"
]
for sel in selectors:
    els = driver.find_elements(By.CSS_SELECTOR, sel)
    if els:
        print(f"  Selector '{sel}': {len(els)} elements")
        print(f"    First text: {els[0].text[:100]!r}")

driver.quit()
print("\nDone!")