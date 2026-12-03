from flask import Flask, request, jsonify
from flask_cors import CORS
import sys
import os
# Add at top with other imports
from db import search_hackathons, get_all_upcoming, delete_expired_hackathons, \
               register_user, login_user

sys.path.insert(0, os.path.dirname(__file__))

from query_parser import answer_with_context #, extract_filters
from db import search_hackathons, get_all_upcoming, delete_expired_hackathons

app = Flask(__name__)
CORS(app)

# Auto cleanup expired hackathons when server starts
print("Cleaning up expired hackathons...")
delete_expired_hackathons()


@app.route("/chat", methods=["POST"])
def chat():
    """
    Main chat endpoint.
    Uses full context based approach — sends all hackathon data to Ollama.
    """
    data = request.get_json()
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"reply": "Please type something!"})

    print(f"\nUser asked: {user_message}")

    # Step 1: Clean expired hackathons before every search
    delete_expired_hackathons()

    # Step 2: Get all upcoming hackathons from Supabase
    all_hackathons = get_all_upcoming(limit=50)
    print(f"Total upcoming hackathons in DB: {len(all_hackathons)}")

    # Step 3: Send user query + all hackathon data to Ollama
    # Ollama will read everything and reply based on full context
    reply = answer_with_context(user_message, all_hackathons)

    return jsonify({
        "reply": reply,
        "count": len(all_hackathons)
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "message": "Hackathon chatbot is running!"
    })

@app.route("/register", methods=["POST"])
def register():
    data     = request.get_json()
    name     = data.get("name", "").strip()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()
    college  = data.get("college", "").strip()
    city     = data.get("city", "").strip()

    if not name or not email or not password:
        return jsonify({"success": False, "message": "Name, email and password are required!"})

    result = register_user(name, email, password, college, city)
    return jsonify(result)


@app.route("/login", methods=["POST"])
def login():
    data     = request.get_json()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password required!"})

    result = login_user(email, password)
    return jsonify(result)


@app.route("/hackathons", methods=["GET"])
def hackathons():
    """Return all upcoming hackathons as JSON for the dashboard."""
    delete_expired_hackathons()
    data = get_all_upcoming(limit=100)
    return jsonify({"hackathons": data, "count": len(data)})

if __name__ == "__main__":
    print("Starting Hackathon Chatbot Server...")
    print("Open http://localhost:5000/health to verify")
    app.run(debug=True, port=5000)