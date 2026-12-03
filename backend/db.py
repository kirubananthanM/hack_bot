from supabase import create_client
from dotenv import load_dotenv
from datetime import date
import os

env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=env_path)

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

print("Connecting to:", url)

if not url or not key:
    raise Exception("SUPABASE_URL or SUPABASE_KEY is missing!")

supabase = create_client(url, key)
print("Supabase connected successfully!")


def delete_expired_hackathons():
    """Automatically delete hackathons whose end_date has passed."""
    try:
        today  = date.today().isoformat()
        result = supabase.table("hackathons") \
            .delete() \
            .lt("end_date", today) \
            .execute()
        print(f"Cleaned up expired hackathons (before {today})")
        return result
    except Exception as e:
        print(f"Error deleting expired hackathons: {e}")
        return None


def save_hackathon(data: dict):
    """Save one hackathon to the database. Skips expired ones."""
    try:
        end_date = data.get("end_date")
        if end_date:
            today = date.today().isoformat()
            if end_date < today:
                print(f"Skipped expired: {data.get('name')} (ended {end_date})")
                return None

        result = supabase.table("hackathons").upsert(data).execute()
        return result
    except Exception as e:
        print(f"Error saving hackathon: {e}")
        return None


def search_hackathons(city=None, keyword=None, limit=20):
    """Fetch only upcoming hackathons from Supabase."""
    try:
        today = date.today().isoformat()
        query = supabase.table("hackathons").select("*")
        query = query.gte("end_date", today)

        if city:
            query = query.ilike("city", f"%{city}%")
        if keyword:
            query = query.ilike("name", f"%{keyword}%")

        query  = query.order("start_date", desc=False)
        result = query.limit(limit).execute()
        return result.data

    except Exception as e:
        print(f"Error fetching hackathons: {e}")
        return []


def get_all_upcoming(limit=50):
    """Get all upcoming hackathons for context based search."""
    try:
        today  = date.today().isoformat()
        result = supabase.table("hackathons") \
            .select("*") \
            .gte("end_date", today) \
            .order("start_date", desc=False) \
            .limit(limit) \
            .execute()
        return result.data
    except Exception as e:
        print(f"Error fetching all hackathons: {e}")
        return []

def register_user(name, email, password, college, city):
    """Register a new user. Returns success/error dict."""
    try:
        # Check if email already exists
        existing = supabase.table("users")\
            .select("id")\
            .eq("email", email)\
            .execute()

        if existing.data:
            return {"success": False, "message": "Email already registered! Please login."}

        # Save new user (plain password — for production use hashing)
        supabase.table("users").insert({
            "name":     name,
            "email":    email,
            "password": password,
            "college":  college,
            "city":     city,
        }).execute()

        return {"success": True, "message": "Registered successfully!",
                "user": {"name": name, "email": email, "college": college, "city": city}}

    except Exception as e:
        print(f"Register error: {e}")
        return {"success": False, "message": "Registration failed. Try again!"}


def login_user(email, password):
    """Login user. Returns success/error dict."""
    try:
        result = supabase.table("users")\
            .select("*")\
            .eq("email", email)\
            .eq("password", password)\
            .execute()

        if not result.data:
            return {"success": False, "message": "Invalid email or password!"}

        user = result.data[0]
        return {
            "success": True,
            "message": "Login successful!",
            "user": {
                "name":    user["name"],
                "email":   user["email"],
                "college": user.get("college", ""),
                "city":    user.get("city", ""),
            }
        }

    except Exception as e:
        print(f"Login error: {e}")
        return {"success": False, "message": "Login failed. Try again!"}