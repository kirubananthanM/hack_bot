import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from hackerearth_scraper import scrape_hackerearth
from devfolio_scraper    import scrape_devfolio
from unstop_scraper      import scrape_unstop
from devpost_scraper     import scrape_devpost
from mlh_scraper         import scrape_mlh

print("=" * 55)
print("   HACKATHON SCRAPER — SOUTH INDIA")
print(f"   Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 55)

results = {}

results["HackerEarth"] = scrape_hackerearth()
print()
results["Devfolio"]    = scrape_devfolio()
print()
results["Unstop"]      = scrape_unstop()
print()
results["Devpost"]     = scrape_devpost()
print()
results["MLH"]         = scrape_mlh()

print()
print("=" * 55)
print("   SCRAPING COMPLETE!")
print("=" * 55)
for source, count in results.items():
    print(f"   {source:<15} → {count} hackathons saved")
print(f"   {'TOTAL':<15} → {sum(results.values())} hackathons saved")
print("=" * 55)