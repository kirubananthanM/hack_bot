import requests
import json
import re

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL      = "llama3.2"

# ─── City data ──────────────────────────────────────────────────────

SOUTH_INDIA_CITIES = {
    "chennai": "Chennai", "madras": "Chennai",
    "bangalore": "Bangalore", "bengaluru": "Bangalore",
    "hyderabad": "Hyderabad", "secunderabad": "Hyderabad",
    "coimbatore": "Coimbatore", "kovai": "Coimbatore",
    "madurai": "Madurai",
    "kochi": "Kochi", "cochin": "Kochi", "ernakulam": "Kochi",
    "trichy": "Trichy", "tiruchirappalli": "Trichy",
    "mysore": "Mysore", "mysuru": "Mysore",
    "vijayawada": "Vijayawada",
    "vizag": "Vizag", "visakhapatnam": "Vizag",
    "guntur": "Guntur", "mangalore": "Mangalore",
    "warangal": "Warangal", "tirupati": "Tirupati",
    "vellore": "Vellore", "salem": "Salem",
}

SOUTH_INDIA_VALID_CITIES = list(set(SOUTH_INDIA_CITIES.values()))

SOUTH_INDIA_REGIONS = [
    "south india", "south indian", "southern india",
    "tamil nadu", "tamilnadu", "karnataka", "kerala",
    "andhra pradesh", "andhra", "telangana",
    "தமிழ்நாடு", "கர்நாடகா", "கேரளா"
]

TECH_KEYWORDS = {
    "ai": "AI", "artificial intelligence": "AI",
    "ml": "ML", "machine learning": "ML",
    "web": "web", "web dev": "web", "web development": "web",
    "blockchain": "blockchain", "crypto": "blockchain",
    "cybersecurity": "cybersecurity", "cyber security": "cybersecurity",
    "cyber": "cybersecurity", "ctf": "cybersecurity",
    "data science": "data science", "data": "data",
    "iot": "IoT", "internet of things": "IoT",
    "hardware": "hardware", "embedded": "hardware",
    "game": "game", "gaming": "game", "game dev": "game",
    "design": "design", "ui": "design", "ux": "design",
    "ui/ux": "design", "uiux": "design",
    "cloud": "cloud", "devops": "devops",
    "open source": "open source",
    "robotics": "robotics", "robot": "robotics",
    "health": "healthcare", "healthcare": "healthcare",
    "medical": "healthcare", "fintech": "fintech",
    "finance": "fintech", "app": "mobile", "mobile": "mobile",
    "android": "mobile", "ios": "mobile",
    "agentic": "AI", "agent": "AI", "llm": "AI",
    "genai": "AI", "generative ai": "AI",
}

# ─── Session state for "show more" ──────────────────────────────────
_session = {
    "last_filters":    {},
    "last_results":    [],
    "shown_ids":       set(),
    "last_query_type": "search",
}

BATCH_SIZE = 10  # show 10 hackathons at a time


# ─── Language and emotion detection ─────────────────────────────────

def detect_language_and_emotion(text: str) -> dict:
    """Detect language and emotion using Python rules — instant."""
    t = text.lower()

    # Tamil script detection
    has_tamil_script = bool(re.search(r'[\u0B80-\u0BFF]', text))

    # Tanglish words
    tanglish = [
        "da", "yaar", "bro", "di", "ma", "pa",
        "iruka", "irukka", "irukkpa", "illa", "illai",
        "paarunga", "paaru", "sollu", "solu", "kaatu",
        "enna", "eppo", "eppadi", "yaen", "romba",
        "konjam", "pakkam", "la ", " la", "nu ", " nu",
        "enral", "enkira", "theriyuma", "theriyala",
        "naan", "nee", "unakku", "enakku",
        "innum", "vera", "onnum", "ellam",
        "aagum", "aavadu", "pannunga", "pannalam",
        "pochu", "achu", "teriuma", "ponga",
    ]

    # Hindi words
    hindi = [
        "kya", "hai", "nahi", "koi", "mein", "se",
        "batao", "bhai", "matlab", "chahiye", "milega",
        "kaise", "kyun", "kaun", "kab", "kahan",
        "hain", "ho", "kar", "raha", "wala",
    ]

    tanglish_score = sum(1 for w in tanglish if w in t)
    hindi_score    = sum(1 for w in hindi if w in t)

    if has_tamil_script:
        language = "tamil"
    elif tanglish_score >= 2:
        language = "tanglish"
    elif hindi_score >= 2:
        language = "hindi"
    else:
        language = "english"

    # Emotion
    excited = ["!!", "omg", "wow", "🔥", "super", "amazing",
               "awesome", "da!", "bro!", "yay", "great"]
    formal  = ["please", "could you", "kindly", "would you",
               "i would like", "may i", "request"]
    frustrated = ["nothing", "not showing", "illa result",
                  "not working", "why", "still", "again",
                  "puriyla", "puriyala", "work aagala"]

    if any(m in t for m in excited) or text.count("!") >= 2:
        emotion = "excited"
    elif any(m in t for m in formal):
        emotion = "formal"
    elif any(m in t for m in frustrated):
        emotion = "frustrated"
    elif "?" in text:
        emotion = "curious"
    else:
        emotion = "casual"

    return {"language": language, "emotion": emotion}


# ─── Query understanding via Ollama ─────────────────────────────────

def understand_query(user_query: str) -> dict:
    """
    Understand user intent — Python rules first, Ollama as enhancement.
    Python rules are instant and reliable.
    Ollama only used to detect city/keyword more accurately.
    """
    # Always use Python rules first — they are reliable and instant
    result = _python_understand(user_query)
    print(f"Python rules result: {result}")
    return result


def _python_understand(user_query: str) -> dict:
    """
    Full Python-based query understanding.
    No Ollama dependency — always works instantly.
    """
    q     = user_query.lower().strip()
    words = q.split()

    lang_info = detect_language_and_emotion(user_query)
    language  = lang_info["language"]

    # ── Intent: Show More ──────────────────────────────────────────
    more_patterns = [
        "show more", "more result", "load more",
        "next", "innum", "innum kaatu", "innum paarunga",
        "vera", "more hackathon", "aur dikhao", "aur batao",
        "next batch", "remaining", "மேலும்", "இன்னும்"
    ]
    if any(p in q for p in more_patterns):
        return {
            "intent": "show_more", "city": None, "region": None,
            "online_only": False, "include_online": False,
            "keyword": None, "specific_hackathon": None,
            "language": language
        }

    # ── Intent: General Question ───────────────────────────────────
    # These patterns ALWAYS mean general question regardless of other words
    definite_general = [
        # English
        "what is", "what are", "what's", "whats",
        "how to", "how do", "how can", "how does", "how it",
        "why should", "why attend", "why participate", "why hackathon",
        "tell me about hackathon", "explain hackathon",
        "what purpose", "what is the purpose", "for what purpose",
        "what happen", "how it work", "how it conduct",
        "benefit", "advantage", "use of hackathon",
        "should i attend", "is it worth", "what will i learn",
        "prepare for hackathon", "how to win", "tips for hackathon",
        "guide for hackathon", "what to bring",
        # Tamil/Tanglish
        "enral enna", "enkira enna", "enna nu", "enna da itu",
        "pathi sollu", "pathi solu", "pathi kelu",
        "theriyuma", "theriyala", "puriyla", "puriyala",
        "yean nadathukirarkal", "yean nadathukiraanga",
        "epadi nadakum", "epadi participate",
        "faida enna", "use enna", "purpose enna",
        "attend pannanum", "attend panlama",
        # Tamil script patterns
        "என்றால் என்ன", "எப்படி", "ஏன்", "என்ன பயன்",
        "என்ன நடக்கும்", "பயன் என்ன",
        # Hindi
        "kya hai", "kaise hota", "kyun hota", "kya fayda",
        "kaise taiyari", "kya seekhunga", "participate kyun",
        "hackathon kya", "purpose kya",
    ]

    has_general = any(p in q for p in definite_general)

    # Check if it starts with question words (strong general indicator)
    question_starters = [
        "what", "how", "why", "when", "where", "which", "who",
        "enna", "epadi", "yean", "enga", "yaen", "eppadi",
        "kya", "kaise", "kyun", "kab", "kahan",
        "என்ன", "எப்படி", "ஏன்", "எங்கே"
    ]
    starts_with_question = any(q.startswith(w) for w in question_starters)

    has_city    = _find_city_fuzzy(q) is not None
    has_keyword = any(kw in q for kw in TECH_KEYWORDS)
    has_hackathon_search = any(p in q for p in [
        "iruka", "irukka", "show", "find", "list", "search",
        "paarunga", "kaatu", "search", "upcoming", "latest"
    ])

    # General if has general patterns AND no city
    if has_general and not has_city:
        return {
            "intent": "general_question", "city": None, "region": None,
            "online_only": False, "include_online": False,
            "keyword": None, "specific_hackathon": None,
            "language": language
        }

    # General if starts with question word and no city and no search word
    if starts_with_question and not has_city and not has_hackathon_search:
        return {
            "intent": "general_question", "city": None, "region": None,
            "online_only": False, "include_online": False,
            "keyword": None, "specific_hackathon": None,
            "language": language
        }

    # ── Intent: Hackathon Detail ───────────────────────────────────
    detail_patterns = [
        "tell me about", "details of", "info about", "pathi sollu",
        "about this hackathon", "more about", "details about"
    ]
    if any(p in q for p in detail_patterns):
        # Try to find hackathon name
        for pat in detail_patterns:
            if pat in q:
                after = q.split(pat)[-1].strip()
                if len(after) > 3:
                    return {
                        "intent": "hackathon_detail", "city": None,
                        "region": None, "online_only": False,
                        "include_online": False, "keyword": None,
                        "specific_hackathon": after, "language": language
                    }

    # ── Intent: Search ─────────────────────────────────────────────
    city        = _find_city_fuzzy(q)
    region      = _find_region(q)
    online_only = _is_online_only(q, city)
    include_all = _should_include_all(q, city, region)
    keyword     = _find_keyword(q)

    return {
        "intent":             "search_hackathon",
        "city":               city,
        "region":             region,
        "online_only":        online_only,
        "include_online":     include_all,
        "keyword":            keyword,
        "specific_hackathon": None,
        "language":           language
    }
def _find_city_fuzzy(query: str) -> str:
    """
    Find city name even with spelling mistakes.
    Uses fuzzy matching — if 80% of characters match, it's a city.
    """
    words = query.lower().split()

    # Direct match first
    for key, val in SOUTH_INDIA_CITIES.items():
        if key in query.lower():
            return val

    # Fuzzy match for each word and combination
    all_city_keys = list(SOUTH_INDIA_CITIES.keys())

    def similarity(a: str, b: str) -> float:
        """Simple character-level similarity."""
        if not a or not b:
            return 0.0
        # Count matching characters
        longer  = max(len(a), len(b))
        shorter = min(len(a), len(b))
        if longer == 0:
            return 1.0
        # Check if shorter is substring or very close
        matches = sum(1 for c in shorter * [0]
                      if c in b) if False else 0
        # Use difflib for better matching
        import difflib
        return difflib.SequenceMatcher(None, a, b).ratio()

    # Check each word against city names
    for word in words:
        if len(word) < 4:  # skip short words
            continue
        best_match = None
        best_score = 0.0
        for city_key in all_city_keys:
            import difflib
            score = difflib.SequenceMatcher(
                None, word, city_key
            ).ratio()
            if score > best_score:
                best_score = score
                best_match = city_key
        # Accept if 75% similar and word is long enough
        if best_score >= 0.75 and best_match:
            print(f"  Fuzzy city match: '{word}' → '{best_match}' ({best_score:.2f})")
            return SOUTH_INDIA_CITIES[best_match]

    # Check two-word combinations
    for i in range(len(words) - 1):
        combo = words[i] + " " + words[i+1]
        for city_key in all_city_keys:
            import difflib
            score = difflib.SequenceMatcher(
                None, combo, city_key
            ).ratio()
            if score >= 0.80:
                return SOUTH_INDIA_CITIES[city_key]

    return None


def _find_region(query: str) -> str:
    """Find South India region mentions."""
    if any(r in query.lower() for r in SOUTH_INDIA_REGIONS):
        return "south_india"
    return None


def _is_online_only(query: str, city: str) -> bool:
    """Check if user specifically wants online hackathons."""
    q = query.lower()
    if city:
        return False
    online_words = ["online", "virtual", "remote", "anywhere", "digital"]
    return any(w in q for w in online_words)


def _should_include_all(query: str, city: str, region: str) -> bool:
    """Check if we should include all hackathons (online + offline)."""
    if city or region:
        return False
    q = query.lower()
    # "any hackathons", "all hackathons", "show hackathons" → include all
    all_patterns = [
        "any hackathon", "all hackathon", "show hackathon",
        "list hackathon", "find hackathon", "ellam", "all",
        "upcoming hackathon", "latest hackathon",
        "எல்லா", "சகல"
    ]
    return any(p in q for p in all_patterns)


def _find_keyword(query: str) -> str:
    """Find technology keyword in query."""
    q = query.lower()
    for kw, val in TECH_KEYWORDS.items():
        if kw in q:
            return val
    return None
def _fallback_understand(query: str) -> dict:
    """Python fallback when Ollama fails."""
    q = query.lower()

    # Detect intent
    general_patterns = [
        "what is", "what are", "how to", "how do", "why",
        "tell me", "explain", "benefits", "tips", "advice",
        "prepare", "enral enna", "enna nu", "kya hai", "kaise",
        "theriyuma", "puriyala", "sollu da", "pathi sollu"
    ]
    more_patterns = [
        "more", "innum", "next", "vera", "show more",
        "load more", "innum kaatu", "next batch"
    ]

    if any(p in q for p in more_patterns):
        intent = "show_more"
    elif any(p in q for p in general_patterns):
        has_city = any(c in q for c in SOUTH_INDIA_CITIES)
        intent   = "general_question" if not has_city else "search_hackathon"
    else:
        intent = "search_hackathon"

    # City
    city = None
    for key, val in SOUTH_INDIA_CITIES.items():
        if key in q:
            city = val
            break

    # Region
    region = None
    if any(r in q for r in SOUTH_INDIA_REGIONS):
        region = "south_india"

    # Online
    online_only    = "online" in q and not city
    include_online = not city and not region

    # Keyword
    keyword = None
    for kw, val in TECH_KEYWORDS.items():
        if kw in q:
            keyword = val
            break

    lang_info = detect_language_and_emotion(query)

    return {
        "intent":             intent,
        "city":               city,
        "region":             region,
        "online_only":        online_only,
        "include_online":     include_online,
        "keyword":            keyword,
        "specific_hackathon": None,
        "language":           lang_info["language"],
    }


# ─── Filter hackathons ───────────────────────────────────────────────

def filter_hackathons(hackathons: list, intent_data: dict) -> tuple:
    """
    Filter hackathons with fuzzy city matching.
    Uses Python-level fuzzy matching instead of exact match.
    """
    import difflib

    city           = intent_data.get("city")
    region         = intent_data.get("region")
    online_only    = intent_data.get("online_only", False)
    include_online = intent_data.get("include_online", False)
    keyword        = intent_data.get("keyword")

    result      = hackathons[:]
    description = []

    # Online only
    if online_only:
        result = [h for h in result if h.get("is_online")]
        description.append("online")

    # Specific city — fuzzy match
    elif city:
        city_low = city.lower()

        def city_matches(h: dict) -> bool:
            """Check if hackathon matches city with fuzzy matching."""
            h_city = (h.get("city") or "").lower()
            h_loc  = (h.get("location") or "").lower()

            # Direct contains check
            if city_low in h_city or city_low in h_loc:
                return True

            # Fuzzy check on city field
            if h_city and len(h_city) > 3:
                score = difflib.SequenceMatcher(
                    None, city_low, h_city
                ).ratio()
                if score >= 0.75:
                    return True

            return False

        result = [h for h in result if city_matches(h)]
        description.append(f"in {city}")

    # South India region — only South India offline cities
    elif region == "south_india":
        south_lower = [c.lower() for c in SOUTH_INDIA_VALID_CITIES]

        def is_south_india(h: dict) -> bool:
            h_city = (h.get("city") or "").lower()
            h_loc  = (h.get("location") or "").lower()
            return any(
                sc in h_city or sc in h_loc
                for sc in south_lower
            )

        result = [h for h in result if is_south_india(h)]
        description.append("in South India")

    # Include all (online + offline)
    elif include_online:
        description.append("upcoming")
        # result stays as all

    # Default — show offline South India + online
    else:
        description.append("upcoming")
        # result stays as all

    # Keyword filter — fuzzy description search
    if keyword:
        kw_low = keyword.lower()
        kw_filtered = [
            h for h in result
            if kw_low in (h.get("name") or "").lower() or
               kw_low in (h.get("description") or "").lower()
        ]
        if kw_filtered:
            result = kw_filtered
            description.append(f"about {keyword}")

    filter_desc = " ".join(description) if description else "upcoming"
    return result, filter_desc


# ─── General question handler ────────────────────────────────────────

def answer_general_question(user_query: str, lang_info: dict) -> str:
    """Use Ollama to answer general hackathon questions naturally."""
    language = lang_info.get("language", "english")
    emotion  = lang_info.get("emotion", "casual")

    lang_rules = {
        "english":  "Reply ONLY in English. Natural, clear English.",
        "tamil":    "Reply ONLY in Tamil script (தமிழ் மட்டும்). Correct Tamil grammar.",
        "tanglish": "Reply ONLY in Tanglish — Tamil words written in English letters. Natural Tanglish like a friend.",
        "hindi":    "Reply ONLY in Hindi. Natural Hindi.",
    }
    emotion_rules = {
        "excited":    "Be very energetic! Use exclamation marks and fire emojis 🔥",
        "casual":     "Be friendly and relaxed like talking to a college friend.",
        "formal":     "Be polite and professional.",
        "frustrated": "Be empathetic and extra helpful.",
        "curious":    "Be enthusiastic and detailed.",
    }

    prompt = f"""You are HackBot — a friendly hackathon expert for South India college students.

User message: "{user_query}"

Answer their question helpfully. Cover what's relevant:
- What is a hackathon, why attend, how it works, how to prepare, benefits for students.
Answer ONLY what they asked — don't dump everything.

STRICT RULES:
1. {lang_rules.get(language, lang_rules["english"])}
2. {emotion_rules.get(emotion, emotion_rules["casual"])}
3. Max 200 words.
4. Use emojis naturally.
5. End with: ask if they want to find hackathons.
6. DO NOT show any hackathon list or database results.

Reply now:"""

    try:
        response = requests.post(OLLAMA_URL, json={
            "model":  MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7, "num_predict": 400}
        }, timeout=90)
        return response.json()["response"].strip()

    except Exception as e:
        print(f"General answer error: {e}")
        return _general_fallback(language)


def _general_fallback(language: str) -> str:
    msgs = {
        "english":  "A hackathon is a 24-48 hour event where developers build innovative solutions! 🚀\n\n• Learn new skills fast\n• Win prizes\n• Build portfolio\n• Network with industry people\n\nWant me to find hackathons for you?",
        "tanglish": "Hackathon nu enna da? 24-48 mani neram la cool projects build pannuvom! 🔥\n\n• Skills fast a kedaikum\n• Prizes win pannalam\n• Portfolio ready aagum\n• Industry connections kedaikum\n\nHackathon search pannava da?",
        "tamil":    "ஹேக்கத்தான் என்பது 24-48 மணி நேர நிகழ்வு! 🚀\n\n• புதிய திறன்கள் கற்கலாம்\n• பரிசுகள் வெல்லலாம்\n• போர்ட்ஃபோலியோ உருவாக்கலாம்\n\nஹேக்கத்தான் தேட விரும்புகிறீர்களா?",
        "hindi":    "Hackathon ek 24-48 ghante ka event hai! 🚀\n\n• Naye skills seekho\n• Prizes jeeto\n• Portfolio banao\n• Networking karo\n\nHackathon dhundne chahte ho?",
    }
    return msgs.get(language, msgs["english"])


# ─── Hackathon detail handler ────────────────────────────────────────

def answer_hackathon_detail(
    hackathon_name: str, hackathons: list, lang_info: dict
) -> str:
    """Show full details of a specific hackathon."""
    language = lang_info.get("language", "english")
    name_low = hackathon_name.lower()

    # Find the hackathon
    match = None
    for h in hackathons:
        if name_low in (h.get("name") or "").lower():
            match = h
            break

    if not match:
        msgs = {
            "english":  f"Sorry! I couldn't find '{hackathon_name}' in my database. Try searching by city or keyword!",
            "tanglish": f"Sori da! '{hackathon_name}' kanna DB la illai. City or keyword la search pannunga!",
            "tamil":    f"மன்னிக்கவும்! '{hackathon_name}' கிடைக்கவில்லை. வேறு முறையில் தேடுங்கள்!",
            "hindi":    f"Sorry! '{hackathon_name}' nahi mila. City ya keyword se try karo!",
        }
        return msgs.get(language, msgs["english"])

    # Format full detail
    name  = match.get("name", "Unknown")
    city  = match.get("city", "Online")
    loc   = match.get("location", city)
    start = match.get("start_date", "TBA")
    end   = match.get("end_date", "TBA")
    stime = match.get("start_time", "")
    etime = match.get("end_time", "")
    url   = match.get("register_url", "No link")
    desc  = match.get("description", "No description available.")
    src   = match.get("source", "").capitalize()

    date_str = f"{start} → {end}"
    if stime:
        date_str += f"  ⏰ {stime}"
        if etime:
            date_str += f" - {etime} UTC"

    headers = {
        "english":  f"Here are the full details for {name}! 📋",
        "tanglish": f"Itho {name} full details da! 📋",
        "tamil":    f"இதோ {name} முழு விவரங்கள்! 📋",
        "hindi":    f"Yeh lo {name} ki puri details! 📋",
    }

    lines = [
        headers.get(language, headers["english"]),
        "",
        f"🏆 {name}",
        f"📅 Date     : {date_str}",
        f"📍 Location : {loc}",
        f"🌐 Source   : {src}",
        f"🔗 Register : {url}",
        "",
        f"📝 About:",
        f"{desc}",
    ]
    return "\n".join(lines)


# ─── Build hackathon list reply ──────────────────────────────────────

def build_hackathon_reply(
    all_results: list,
    intent_data: dict,
    filter_desc: str,
    lang_info: dict,
    is_more: bool = False
) -> str:
    """Build formatted reply — paginated 10 at a time."""
    global _session

    language = lang_info.get("language", "english")
    emotion  = lang_info.get("emotion", "casual")
    city     = intent_data.get("city")
    online   = intent_data.get("online_only", False)

    # Get unshown hackathons
    shown_ids    = _session["shown_ids"] if is_more else set()
    not_shown    = [h for h in all_results
                    if h.get("id") not in shown_ids]
    current_batch = not_shown[:BATCH_SIZE]
    remaining     = len(not_shown) - len(current_batch)

    # Update session
    for h in current_batch:
        _session["shown_ids"].add(h.get("id"))

    # No results
    if not current_batch and not is_more:
        online_reminder = {
            "english":  "💡 Tip: Online hackathons are also available! Try asking 'show online hackathons'.",
            "tanglish": "💡 Tip: Online hackathons iruku da! 'Online hackathon kaatu' nu kelu!",
            "tamil":    "💡 குறிப்பு: Online ஹேக்கத்தான்களும் உள்ளன! 'Online hackathon காட்டு' என்று கேளுங்கள்.",
            "hindi":    "💡 Tip: Online hackathons bhi available hain! 'Online hackathon dikhao' try karo.",
        }
        no_result = {
            "english":  f"Sorry! No hackathons found {filter_desc} right now 😔\n\n{online_reminder['english']}",
            "tanglish": f"Sori da! {filter_desc} hackathon illai ippo 😔\n\n{online_reminder['tanglish']}",
            "tamil":    f"மன்னிக்கவும்! {filter_desc} ஹேக்கத்தான் இல்லை 😔\n\n{online_reminder['tamil']}",
            "hindi":    f"Sorry! {filter_desc} mein koi hackathon nahi 😔\n\n{online_reminder['hindi']}",
        }
        return no_result.get(language, no_result["english"])

    if not current_batch and is_more:
        end_msgs = {
            "english":  "That's all the hackathons I have for this search! 🏁 Try a different city or keyword for more.",
            "tanglish": "Ippo ellam kaatitaen da! 🏁 Vera city or keyword try pannunga!",
            "tamil":    "அவ்வளவுதான்! 🏁 வேறு தேடலில் முயற்சிக்கவும்.",
            "hindi":    "Bas itna hi tha! 🏁 Doosri city ya keyword try karo.",
        }
        return end_msgs.get(language, end_msgs["english"])

    # Build greeting
    count = len(current_batch)
    total = len(all_results)

    if is_more:
        greetings = {
            "english":  f"Here are {count} more hackathons! 🚀",
            "tanglish": f"Itho innum {count} hackathon da! 🚀",
            "tamil":    f"இன்னும் {count} ஹேக்கத்தான்! 🚀",
            "hindi":    f"Yeh lo {count} aur hackathons! 🚀",
        }
    else:
        greetings = {
            ("tanglish", "excited"):   f"Ayyo super da! 🔥 {total} hackathon ketta! 🚀",
            ("tanglish", "casual"):    f"Itho da {filter_desc} hackathon list! 😎",
            ("tanglish", "formal"):    f"Vanakkam! {filter_desc} hackathon list itho! 🙏",
            ("tanglish", "frustrated"):f"Seri da! Itho {filter_desc} hackathon! 😄",
            ("tanglish", "curious"):   f"Aaha! {total} hackathon ketta! 🤓",
            ("tamil",    "excited"):   f"அருமை! 🔥 {total} ஹேக்கத்தான்! 🚀",
            ("tamil",    "casual"):    f"சரி! இதோ {filter_desc} ஹேக்கத்தான்கள்! 😊",
            ("tamil",    "formal"):    f"வணக்கம்! {filter_desc} ஹேக்கத்தான்! 🙏",
            ("hindi",    "excited"):   f"Waah! 🔥 {total} hackathon mile! 🚀",
            ("hindi",    "casual"):    f"Haan! {filter_desc} hackathon dekho! 😎",
            ("hindi",    "formal"):    f"Namaste! {filter_desc} hackathon list! 🙏",
            ("english",  "excited"):   f"Oh yeah! 🔥 Found {total} hackathon(s) {filter_desc}! 🚀",
            ("english",  "casual"):    f"Hey! Here are {total} hackathon(s) {filter_desc}! 😊",
            ("english",  "formal"):    f"Here are the hackathons {filter_desc}! 🙏",
            ("english",  "frustrated"):f"No worries! Found {total} hackathon(s)! 😄",
            ("english",  "curious"):   f"Found {total} hackathon(s) {filter_desc}! 🤓",
        }

    if is_more:
        greeting = greetings.get(language, greetings["english"])
    else:
        greeting = greetings.get(
            (language, emotion),
            f"Found {total} hackathon(s) {filter_desc}! 🚀"
        )

    lines = [greeting, ""]

    # Separate in-person and online
    in_person  = [h for h in current_batch if not h.get("is_online")]
    online_hks = [h for h in current_batch if h.get("is_online")]

    if in_person:
        if online_hks:
            lines.append("📍 In-person:")
            lines.append("")
        for i, h in enumerate(in_person, 1):
            lines += _format_card(h, i)

    if online_hks:
        if in_person:
            lines.append("")
            lines.append("🌐 Online:")
            lines.append("")
        for i, h in enumerate(online_hks, len(in_person) + 1):
            lines += _format_card(h, i)

    # Remaining count + prompt for more
    if remaining > 0:
        lines.append("")
        more_prompts = {
            "english":  f"📌 Showing {count} of {total}. Say 'show more' for {min(remaining, BATCH_SIZE)} more!",
            "tanglish": f"📌 {total} la {count} kaatinen. 'Innum kaatu' nu solu {min(remaining, BATCH_SIZE)} more paakalaam!",
            "tamil":    f"📌 {total} ல் {count} காட்டினேன். 'இன்னும் காட்டு' என்று கேளுங்கள்!",
            "hindi":    f"📌 {total} mein se {count} dikhaya. 'Aur dikhao' bolo {min(remaining, BATCH_SIZE)} aur dekhne ke liye!",
        }
        lines.append(more_prompts.get(language, more_prompts["english"]))

    # Online reminder when showing offline only
    if not online and not intent_data.get("include_online") and in_person and not online_hks:
        lines.append("")
        online_reminders = {
            "english":  "💡 Online hackathons are also available! Ask 'show online hackathons' to see them.",
            "tanglish": "💡 Online hackathons um iruku da! 'Online hackathon kaatu' nu kelu!",
            "tamil":    "💡 Online ஹேக்கத்தான்களும் உள்ளன! 'Online hackathon காட்டு' என்று கேளுங்கள்.",
            "hindi":    "💡 Online hackathons bhi hain! 'Online hackathon dikhao' bolo!",
        }
        lines.append(online_reminders.get(language, online_reminders["english"]))

    endings = {
        "english":  "Good luck! 💪🔥",
        "tanglish": "All the best da! 💪🔥",
        "tamil":    "வாழ்த்துக்கள்! 💪🔥",
        "hindi":    "All the best! 💪🔥",
    }
    lines.append("")
    lines.append(endings.get(language, endings["english"]))

    return "\n".join(lines)


def _format_card(h: dict, index: int) -> list:
    """Format one hackathon card — no description by default."""
    name  = h.get("name", "Unknown")
    city  = h.get("city", "Online")
    loc   = h.get("location", city)
    start = h.get("start_date", "TBA")
    end   = h.get("end_date", "TBA")
    stime = h.get("start_time", "")
    etime = h.get("end_time", "")
    url   = h.get("register_url", "No link")

    date_str = start
    if end and end != start:
        date_str += f" → {end}"
    if stime and stime not in ("00:00", ""):
        date_str += f"  ⏰ {stime}"
        if etime and etime not in ("00:00", ""):
            date_str += f" - {etime} UTC"

    return [
        f"{index}. 🏆 {name}",
        f"   📅 {date_str}",
        f"   📍 {loc}",
        f"   🔗 {url}",
        "",
    ]


# ─── Main entry point ────────────────────────────────────────────────

def answer_with_context(user_query: str, hackathons: list) -> str:
    """
    Main function — understands user intent and responds correctly.
    """
    global _session

    # Detect language and emotion
    lang_info = detect_language_and_emotion(user_query)
    print(f"Lang: {lang_info['language']}, Emotion: {lang_info['emotion']}")

    # Understand intent via Ollama
    print("Understanding intent...")
    intent_data = understand_query(user_query)
    print(f"Intent: {intent_data}")

    intent = intent_data.get("intent", "search_hackathon")

    # Override language with detected one if Ollama missed it
    if lang_info["language"] != "english":
        intent_data["language"] = lang_info["language"]

    # Route based on intent
    if intent == "general_question":
        print("→ General question")
        _session["shown_ids"] = set()  # reset pagination
        return answer_general_question(user_query, lang_info)

    elif intent == "hackathon_detail":
        print("→ Hackathon detail")
        name = intent_data.get("specific_hackathon", "")
        return answer_hackathon_detail(name, hackathons, lang_info)

    elif intent == "show_more":
        print("→ Show more")
        # Use last search filters
        if not _session["last_results"]:
            msgs = {
                "english":  "Please search for hackathons first! Try 'hackathons in Chennai'.",
                "tanglish": "Da, first hackathon search pannu! 'Chennai hackathon' nu kelu.",
                "tamil":    "முதலில் ஹேக்கத்தான் தேடுங்கள்!",
                "hindi":    "Pehle hackathon search karo!",
            }
            return msgs.get(lang_info["language"], msgs["english"])

        return build_hackathon_reply(
            _session["last_results"],
            _session["last_filters"],
            _session["last_filter_desc"],
            lang_info,
            is_more=True
        )

    else:  # search_hackathon
        print("→ Hackathon search")
        # Reset pagination for new search
        _session["shown_ids"]      = set()
        _session["last_filters"]   = intent_data
        _session["last_query_type"] = "search"

        filtered, filter_desc = filter_hackathons(hackathons, intent_data)
        print(f"Filtered: {len(filtered)} ({filter_desc})")

        # Save for show_more
        _session["last_results"]     = filtered
        _session["last_filter_desc"] = filter_desc

        return build_hackathon_reply(
            filtered, intent_data, filter_desc, lang_info
        )
    