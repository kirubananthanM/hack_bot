from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
import time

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

driver.get("https://devfolio.co/hackathons")
print("Waiting for page to load...")
time.sleep(8)

for i in range(5):
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(3)

print(f"Page title: {driver.title}")
print(f"Page size: {len(driver.page_source)}")
print()

# Print all links
links = driver.find_elements(By.TAG_NAME, "a")
print(f"Total links found: {len(links)}")
print()

for link in links[:50]:
    href = link.get_attribute("href")
    text = link.text.strip()[:50]
    if href:
        print(f"  {repr(text):40s} -> {href}")

driver.quit()