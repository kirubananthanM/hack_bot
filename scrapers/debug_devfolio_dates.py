from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time
import re

options = Options()
options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1920,1080")
options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

# Test on a hackathon that had a date
driver.get("https://ctrl-build.devfolio.co/")
print("Loading page...")
time.sleep(5)

# Print full page text to see date format
page_text = driver.find_element(By.TAG_NAME, "body").text
print("=== PAGE TEXT (first 3000 chars) ===")
print(page_text[:3000])

print("\n=== SEARCHING FOR DATE PATTERNS ===")

# Search for date-like patterns in page text
date_patterns = [
    r'\d{1,2}\s+\w+\s+\d{4}',          # 10 April 2026
    r'\w+\s+\d{1,2},?\s+\d{4}',        # April 10, 2026
    r'\d{4}-\d{2}-\d{2}',              # 2026-04-10
    r'\d{1,2}/\d{1,2}/\d{4}',          # 10/04/2026
    r'\w{3}\s+\d{1,2},?\s+\d{4}',      # Apr 10, 2026
]

for pattern in date_patterns:
    matches = re.findall(pattern, page_text)
    if matches:
        print(f"Pattern '{pattern}': {matches[:5]}")

# Also check HTML source for date data
print("\n=== SEARCHING IN HTML SOURCE ===")
source = driver.page_source
time_tags = re.findall(r'<time[^>]*>([^<]+)</time>', source)
print(f"Time tags: {time_tags[:10]}")

date_in_html = re.findall(r'"date[^"]*":\s*"([^"]+)"', source)
print(f"Date in JSON: {date_in_html[:10]}")

starts_at = re.findall(r'starts_at["\s:]+([^\s,"]+)', source)
print(f"starts_at: {starts_at[:5]}")

ends_at = re.findall(r'ends_at["\s:]+([^\s,"]+)', source)
print(f"ends_at: {ends_at[:5]}")

driver.quit()