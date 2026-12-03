import re
from datetime import datetime, date


# ─── City detection ─────────────────────────────────────────────────

CITY_MAP = {
    "chennai":    "Chennai",
    "bangalore":  "Bangalore",
    "bengaluru":  "Bangalore",
    "hyderabad":  "Hyderabad",
    "coimbatore": "Coimbatore",
    "madurai":    "Madurai",
    "kochi":      "Kochi",
    "cochin":     "Kochi",
    "trichy":     "Trichy",
    "mysore":     "Mysore",
    "vijayawada": "Vijayawada",
    "vizag":      "Vizag",
    "mangalore":  "Mangalore",
    "guntur":     "Guntur",
    "warangal":   "Warangal",
}

SOUTH_INDIA_KEYWORDS = list(CITY_MAP.keys()) + [
    "tamil", "kerala", "andhra", "telangana",
    "karnataka", "india", "online", "virtual"
]


def extract_city(text: str) -> str:
    """Find South Indian city from text."""
    text_low = text.lower()
    for key, val in CITY_MAP.items():
        if key in text_low:
            return val
    return "Online"


def is_south_india(text: str) -> bool:
    """Check if text mentions South India or online."""
    text_low = text.lower()
    return any(k in text_low for k in SOUTH_INDIA_KEYWORDS)


# ─── Date formats ───────────────────────────────────────────────────

DATE_FORMATS = [
    "%B %d, %Y",     # April 18, 2026
    "%b %d, %Y",     # Apr 18, 2026
    "%B %d %Y",      # April 18 2026
    "%b %d %Y",      # Apr 18 2026
    "%d %B %Y",      # 18 April 2026
    "%d %b %Y",      # 18 Apr 2026
    "%Y-%m-%d",      # 2026-04-18
    "%d/%m/%Y",      # 18/04/2026
    "%m/%d/%Y",      # 04/18/2026
    "%b %d",         # Apr 18 (no year — need to add year manually)
    "%B %d",         # April 18 (no year)
    "%b. %d, %Y",    # Apr. 18, 2026
]

TIME_FORMATS = [
    "%I:%M %p",      # 01:30 PM
    "%H:%M",         # 13:30
    "%I:%M:%S %p",   # 01:30:00 PM
    "%I %p",         # 01 PM
]


def parse_date(date_str: str, default_year: str = None) -> str:
    """
    Convert any date string to YYYY-MM-DD format.
    Handles both short and full month names.
    Returns None if parsing fails.
    """
    if not date_str:
        return None

    date_str = date_str.strip()
    date_str = re.sub(r'\s+', ' ', date_str)

    # Remove timezone and extra text
    date_str = re.sub(
        r'\s*(UTC|IST|GMT|EST|PST|CST)\s*(\([^)]*\))?', '', date_str
    ).strip()

    # Extract just the date part if there is extra text
    # e.g. "April 18, 2026. You will participate..." → "April 18, 2026"
    date_match = re.search(r'([A-Za-z]+ \d{1,2},?\s*\d{4})', date_str)
    if date_match:
        date_str = date_match.group(1).replace(",", "").strip()

    # Try all date formats
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(date_str, fmt)
            # If no year in format, use default_year or current year
            if "%Y" not in fmt:
                year = int(default_year) if default_year else datetime.now().year
                dt   = dt.replace(year=year)
            return dt.strftime("%Y-%m-%d")
        except:
            continue

    return None


def parse_time(time_str: str) -> str:
    """
    Convert time string like '01:30 PM' to '13:30' (24hr format).
    Returns None if parsing fails.
    """
    if not time_str:
        return None

    time_str = time_str.strip()
    time_str = re.sub(r'\s*(UTC|IST|GMT|EST|PST)', '', time_str).strip()

    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(time_str, fmt).strftime("%H:%M")
        except:
            continue

    return None


# ─── Method 1: Extract from ISO dates in HTML source ────────────────
# Used by: Devfolio, MLH

def extract_dates_from_html(page_source: str) -> dict:
    """
    Extract dates and times from HTML source code.
    Looks for ISO format: 2026-04-06T02:30:00+00:00
    Works for: Devfolio, MLH
    """
    result = {
        "start_date": None,
        "start_time": None,
        "end_date":   None,
        "end_time":   None,
    }

    try:
        # Find ALL ISO datetime values in the page
        iso_pattern = r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}'
        all_dates   = re.findall(iso_pattern, page_source)

        # Filter out past dates
        today      = date.today().isoformat()
        future_dts = []
        for d in all_dates:
            try:
                dt = datetime.strptime(d, "%Y-%m-%dT%H:%M:%S")
                future_dts.append(dt)
            except:
                continue

        # Sort by date
        future_dts.sort()

        # Try specific patterns first (most accurate)
        starts = re.findall(
            r'starts_at["\s:]+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})',
            page_source
        )
        ends = re.findall(
            r'ends_at["\s:]+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})',
            page_source
        )

        if starts:
            dt = datetime.strptime(starts[0], "%Y-%m-%dT%H:%M:%S")
            result["start_date"] = dt.strftime("%Y-%m-%d")
            result["start_time"] = dt.strftime("%H:%M")

        if ends:
            dt = datetime.strptime(ends[0], "%Y-%m-%dT%H:%M:%S")
            result["end_date"] = dt.strftime("%Y-%m-%d")
            result["end_time"] = dt.strftime("%H:%M")

        # Fallback: use first and last ISO date found
        if not result["start_date"] and len(future_dts) >= 2:
            result["start_date"] = future_dts[0].strftime("%Y-%m-%d")
            result["start_time"] = future_dts[0].strftime("%H:%M")
            result["end_date"]   = future_dts[-1].strftime("%Y-%m-%d")
            result["end_time"]   = future_dts[-1].strftime("%H:%M")
        elif not result["start_date"] and len(future_dts) == 1:
            result["end_date"] = future_dts[0].strftime("%Y-%m-%d")
            result["end_time"] = future_dts[0].strftime("%H:%M")

    except Exception as e:
        print(f"    HTML date extraction error: {e}")

    return result


# ─── Method 2: Extract from page text using regex ───────────────────
# Used by: HackerEarth, Unstop, Devpost

def extract_start_end(page_text: str) -> dict:
    """
    Extract start and end date+time from visible page text.
    Works for: HackerEarth, Unstop, Devpost
    """
    result = {
        "start_date": None,
        "start_time": None,
        "end_date":   None,
        "end_time":   None,
    }

    # --- Pattern 1: "Mar 02 - Apr 07, 2026" (Devpost style) ---
    range_match = re.search(
        r'(\w{3,9}\.?\s+\d{1,2})\s*[-–]\s*(\w{3,9}\.?\s+\d{1,2},?\s*\d{4})',
        page_text, re.IGNORECASE
    )
    if range_match:
        year_match = re.search(r'\d{4}', range_match.group(2))
        year       = year_match.group() if year_match else str(datetime.now().year)
        result["start_date"] = parse_date(range_match.group(1), default_year=year)
        result["end_date"]   = parse_date(range_match.group(2))

    # --- Pattern 2: "APR 03 - 05" (MLH style — same month) ---
    if not result["start_date"]:
        mlh_match = re.search(
            r'([A-Z]{3})\s+(\d{1,2})\s*[-–]\s*(\d{1,2})',
            page_text
        )
        if mlh_match:
            month = mlh_match.group(1)
            year  = str(datetime.now().year)
            result["start_date"] = parse_date(f"{month} {mlh_match.group(2)} {year}")
            result["end_date"]   = parse_date(f"{month} {mlh_match.group(3)} {year}")

    # --- Pattern 3: Keyword based (HackerEarth/Unstop) ---
    start_patterns = [
        r"STARTS?\s+ON\s*:?\s*([^\n]+)",
        r"Start\s+Date\s*:?\s*([^\n]+)",
        r"Registration\s+Start\s*:?\s*([^\n]+)",
        r"starts?\s+on\s*:?\s*([^\n]+)",
        r"Begin\s*:?\s*([^\n]+)",
        r"From\s*:?\s*([A-Z][a-z]+ \d{1,2}, \d{4})",
    ]
    if not result["start_date"]:
        for pattern in start_patterns:
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                raw  = match.group(1).strip()
                date_match = re.search(r'([A-Za-z]+ \d{1,2},?\s*\d{4})', raw)
                if date_match:
                    result["start_date"] = parse_date(date_match.group(1))
                    time_match = re.search(r'(\d{1,2}:\d{2}\s*(?:AM|PM)?)', raw)
                    if time_match:
                        result["start_time"] = parse_time(time_match.group(1))
                    break

    end_patterns = [
        r"ENDS?\s+ON\s*:?\s*([^\n]+)",
        r"End\s+Date\s*:?\s*([^\n]+)",
        r"Registration\s+(?:End|Close)\s*:?\s*([^\n]+)",
        r"ends?\s+on\s*:?\s*([^\n]+)",
        r"Deadline\s*:?\s*([^\n]+)",
        r"Submission\s+Deadline\s*:?\s*([^\n]+)",
        r"closes?\s+on\s*:?\s*([^\n]+)",
        r"Registration closes on\s*:?\s*([^\n]+)",
    ]
    if not result["end_date"]:
        for pattern in end_patterns:
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                raw  = match.group(1).strip()
                date_match = re.search(r'([A-Za-z]+ \d{1,2},?\s*\d{4})', raw)
                if date_match:
                    result["end_date"] = parse_date(date_match.group(1))
                    time_match = re.search(r'(\d{1,2}:\d{2}\s*(?:AM|PM)?)', raw)
                    if time_match:
                        result["end_time"] = parse_time(time_match.group(1))
                    break

    return result


# ─── Method 3: Devpost specific ─────────────────────────────────────

def extract_devpost_dates(page_text: str) -> dict:
    """
    Extract dates from Devpost page text.
    Devpost format: "Mar 02 - Apr 07, 2026"
    """
    result = {
        "start_date": None,
        "start_time": None,
        "end_date":   None,
        "end_time":   None,
    }

    # Pattern: "Mar 02 - Apr 07, 2026"
    match = re.search(
        r'([A-Za-z]{3}\.?\s+\d{1,2})\s*[-–]\s*([A-Za-z]{3}\.?\s+\d{1,2},?\s*\d{4})',
        page_text, re.IGNORECASE
    )
    if match:
        year_m = re.search(r'\d{4}', match.group(2))
        year   = year_m.group() if year_m else str(datetime.now().year)
        result["start_date"] = parse_date(f"{match.group(1)} {year}")
        result["end_date"]   = parse_date(match.group(2))
        return result

    # Pattern: "Apr 03 - 05, 2026" (same month)
    match2 = re.search(
        r'([A-Za-z]{3}\.?\s+\d{1,2})\s*[-–]\s*(\d{1,2}),?\s*(\d{4})',
        page_text, re.IGNORECASE
    )
    if match2:
        month = re.search(r'[A-Za-z]{3}', match2.group(1)).group()
        year  = match2.group(3)
        result["start_date"] = parse_date(f"{match2.group(1)} {year}")
        result["end_date"]   = parse_date(f"{month} {match2.group(2)} {year}")

    return result


# ─── Method 4: MLH specific ─────────────────────────────────────────

def extract_mlh_dates(card_text: str) -> dict:
    """
    Extract dates from MLH event card text.
    MLH format: "APR 03 - 05" or "APR 03 - MAY 05"
    """
    result = {
        "start_date": None,
        "start_time": None,
        "end_date":   None,
        "end_time":   None,
    }

    year = str(datetime.now().year)

    # Pattern: "APR 03 - 05" (same month, no end month)
    match1 = re.search(
        r'([A-Z]{3})\s+(\d{1,2})\s*[-–]\s*(\d{1,2})',
        card_text
    )
    if match1:
        month = match1.group(1)
        result["start_date"] = parse_date(f"{month} {match1.group(2)} {year}")
        result["end_date"]   = parse_date(f"{month} {match1.group(3)} {year}")
        return result

    # Pattern: "APR 03 - MAY 05" (different months)
    match2 = re.search(
        r'([A-Z]{3})\s+(\d{1,2})\s*[-–]\s*([A-Z]{3})\s+(\d{1,2})',
        card_text
    )
    if match2:
        result["start_date"] = parse_date(f"{match2.group(1)} {match2.group(2)} {year}")
        result["end_date"]   = parse_date(f"{match2.group(3)} {match2.group(4)} {year}")

    return result

# ─── Method 5: Description extraction ─────────────────────────────────────────

def extract_description(driver, selectors: list, max_chars: int = 500) -> str:
    """
    Try multiple CSS selectors to find description text.
    Returns first non-empty result.
    """
    from selenium.webdriver.common.by import By
    
    for selector in selectors:
        try:
            el   = driver.find_element(By.CSS_SELECTOR, selector)
            text = el.text.strip()
            if text and len(text) > 30:
                # Clean up extra whitespace
                text = ' '.join(text.split())
                return text[:max_chars]
        except:
            continue
    
    # Fallback — get first large paragraph from body
    try:
        from selenium.webdriver.common.by import By
        paras = driver.find_elements(By.TAG_NAME, "p")
        for p in paras:
            text = p.text.strip()
            if len(text) > 80:
                return ' '.join(text.split())[:max_chars]
    except:
        pass
    
    return ""
def extract_unstop_dates(page_text: str, page_source: str) -> dict:
    """
    Extract dates from Unstop pages.
    
    Unstop shows dates in two ways:
    1. Text: "06 Apr 26, 01:39 PM IST --> 19 Apr 26, 04:39 PM IST"
    2. HTML: ISO format "2026-04-19T16:39:00"
    """
    result = {
        "start_date": None,
        "start_time": None,
        "end_date":   None,
        "end_time":   None,
    }

    # Method 1: Extract from HTML ISO dates (most reliable)
    iso_dates = re.findall(
        r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',
        page_source
    )

    if iso_dates:
        # Filter future dates and sort them
        today = date.today().isoformat()
        future = []
        for d in iso_dates:
            try:
                dt = datetime.strptime(d, "%Y-%m-%dT%H:%M:%S")
                future.append(dt)
            except:
                continue

        future.sort()

        if len(future) >= 2:
            result["start_date"] = future[0].strftime("%Y-%m-%d")
            result["start_time"] = future[0].strftime("%H:%M")
            result["end_date"]   = future[-1].strftime("%Y-%m-%d")
            result["end_time"]   = future[-1].strftime("%H:%M")
        elif len(future) == 1:
            result["end_date"] = future[0].strftime("%Y-%m-%d")
            result["end_time"] = future[0].strftime("%H:%M")

        return result

    # Method 2: Extract from page text
    # Unstop format: "06 Apr 26, 01:39 PM IST"
    # Note: "Apr 26" means April 2026 (2-digit year!)
    unstop_pattern = re.findall(
        r'(\d{1,2}\s+\w{3}\s+\d{2}),?\s*(\d{1,2}:\d{2}\s*(?:AM|PM))\s*IST',
        page_text, re.IGNORECASE
    )

    parsed_dts = []
    for date_part, time_part in unstop_pattern:
        try:
            # Convert "06 Apr 26" to "06 Apr 2026"
            parts = date_part.strip().split()
            if len(parts) == 3 and len(parts[2]) == 2:
                parts[2] = "20" + parts[2]
            full_date = " ".join(parts)

            dt = datetime.strptime(
                f"{full_date} {time_part.strip()}",
                "%d %b %Y %I:%M %p"
            )
            parsed_dts.append(dt)
        except Exception as e:
            continue

    parsed_dts.sort()

    if len(parsed_dts) >= 2:
        result["start_date"] = parsed_dts[0].strftime("%Y-%m-%d")
        result["start_time"] = parsed_dts[0].strftime("%H:%M")
        result["end_date"]   = parsed_dts[-1].strftime("%Y-%m-%d")
        result["end_time"]   = parsed_dts[-1].strftime("%H:%M")
    elif len(parsed_dts) == 1:
        result["end_date"] = parsed_dts[0].strftime("%Y-%m-%d")
        result["end_time"] = parsed_dts[0].strftime("%H:%M")

    # Method 3: Look for Registration Deadline specifically
    if not result["end_date"]:
        deadline_match = re.search(
            r'Registration Deadline[^\n]*\n[^\n]*\n(\d{1,2}\s+\w{3}\s+\d{2}),?\s*(\d{1,2}:\d{2}\s*(?:AM|PM))',
            page_text, re.IGNORECASE
        )
        if deadline_match:
            try:
                parts = deadline_match.group(1).strip().split()
                if len(parts[2]) == 2:
                    parts[2] = "20" + parts[2]
                full = " ".join(parts)
                dt   = datetime.strptime(
                    f"{full} {deadline_match.group(2).strip()}",
                    "%d %b %Y %I:%M %p"
                )
                result["end_date"] = dt.strftime("%Y-%m-%d")
                result["end_time"] = dt.strftime("%H:%M")
            except:
                pass

    return result