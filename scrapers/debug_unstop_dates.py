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

url = "https://unstop.com/hackathons/quantix-rvr-jc-college-of-engineering-rvrjcce-guntur-1670532"
driver.get(url)
print("Loading...")
time.sleep(5)

page_text   = driver.find_element(By.TAG_NAME, "body").text
page_source = driver.page_source

print("=== PAGE TEXT (first 3000 chars) ===")
print(page_text[:3000])

print("\n=== DATE PATTERNS IN TEXT ===")
patterns = [
    r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',
    r'\w+ \d{1,2},?\s*\d{4}',
    r'\d{1,2}\s+\w+\s+\d{4}',
    r'\d{1,2}/\d{1,2}/\d{4}',
    r'\d{1,2}-\d{1,2}-\d{4}',
]
for p in patterns:
    found = re.findall(p, page_text)[:5]
    if found:
        print(f"  {p}: {found}")

print("\n=== ISO DATES IN HTML ===")
iso = re.findall(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}', page_source)
print(f"  ISO dates: {list(set(iso))[:10]}")

print("\n=== REGISTRATION/DEADLINE LINES ===")
for line in page_text.split("\n"):
    line = line.strip()
    if any(k in line.lower() for k in ["deadline", "register", "date", "start", "end", "close", "open", "left"]):
        if len(line) > 5:
            print(f"  {line!r}")

driver.quit()