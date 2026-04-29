"""
AI Study Planner - Production Flask Application
================================================
A full-stack SaaS-grade study assistant with multi-chat AI support.
"""

import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify, g
)
from werkzeug.security import generate_password_hash, check_password_hash

# ─── App Configuration ───────────────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-in-production-xyz123")

DATABASE = "database.db"
CHAT_CHAR_LIMIT = 6000  # Total character limit per chat

# ─── Database Helpers ────────────────────────────────────────────────────────

def get_db():
    """Return a database connection, reusing within request context."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # rows behave like dicts
    return g.db


@app.teardown_appcontext
def close_db(error):
    """Close DB connection at end of request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables if they don't exist."""
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT    NOT NULL UNIQUE,
            password TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS chats (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            title      TEXT    NOT NULL DEFAULT 'New Chat',
            created_at TEXT    NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id   INTEGER NOT NULL,
            role      TEXT    NOT NULL CHECK(role IN ('user','ai')),
            content   TEXT    NOT NULL,
            timestamp TEXT    NOT NULL,
            FOREIGN KEY (chat_id) REFERENCES chats(id)
        );
    """)
    db.commit()


# ─── Auth Decorator ──────────────────────────────────────────────────────────

def login_required(f):
    """Redirect to login if the user is not authenticated."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ─── AI Integration ──────────────────────────────────────────────────────────

def generate_response(user_input: str, chat_history: list) -> str:
    """
    Generate an AI response for the study planner.

    To connect to Claude API, replace the placeholder below with:

    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    messages = [
        {"role": msg["role"] if msg["role"] == "user" else "assistant",
         "content": msg["content"]}
        for msg in chat_history
    ]
    messages.append({"role": "user", "content": user_input})

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1024,
        system="You are an expert AI Study Planner. Help students create schedules, "
               "explain concepts, suggest study techniques, and provide motivation.",
        messages=messages
    )
    return response.content[0].text
    """

    # ── Placeholder response logic (replace with Claude above) ──
    lower = user_input.lower()

    if any(w in lower for w in ["schedule", "plan", "timetable"]):
        return (
            "📅 **Study Schedule Suggestion**\n\n"
            "Here's a balanced daily plan:\n"
            "- **6:00–7:00 AM** — Morning review (previous day's notes)\n"
            "- **9:00–11:00 AM** — Deep work block #1 (hardest subject)\n"
            "- **11:15–12:00 PM** — Practice problems\n"
            "- **2:00–4:00 PM** — Deep work block #2\n"
            "- **4:15–5:00 PM** — Flashcard review (Anki / spaced repetition)\n"
            "- **8:00–9:00 PM** — Light reading or revision\n\n"
            "Would you like me to customize this for your subjects? 📚"
        )

    if any(w in lower for w in ["technique", "method", "how to study", "tips"]):
        return (
            "🧠 **Evidence-Based Study Techniques**\n\n"
            "1. **Pomodoro** — 25 min focus, 5 min break\n"
            "2. **Active Recall** — Test yourself instead of re-reading\n"
            "3. **Spaced Repetition** — Review at increasing intervals\n"
            "4. **Feynman Method** — Explain it simply to understand deeply\n"
            "5. **Interleaving** — Mix subjects to boost retention\n\n"
            "Which technique would you like to explore further?"
        )

    if any(w in lower for w in ["exam", "test", "prepare"]):
        return (
            "📝 **Exam Preparation Strategy**\n\n"
            "- Start **2 weeks before** — don't cram!\n"
            "- Create a topic checklist and track completion\n"
            "- Do **past papers** under timed conditions\n"
            "- Focus extra time on weak areas (use past scores as a guide)\n"
            "- Sleep 7–8 hours the night before — memory consolidates during sleep\n\n"
            "What subject are you preparing for? I can give targeted advice! 🎯"
        )

    if any(w in lower for w in ["motivation", "procrastinat", "focus", "distract"]):
        return (
            "💪 **Beating Procrastination**\n\n"
            "Try the **2-Minute Rule**: if it takes less than 2 minutes, do it NOW.\n\n"
            "For bigger tasks:\n"
            "- Break them into **tiny steps** (first step = open the textbook)\n"
            "- Remove phone from your study space\n"
            "- Use **site blockers** (Cold Turkey, Freedom)\n"
            "- Reward yourself after each Pomodoro session\n\n"
            "Remember: you don't need motivation to start — starting creates motivation! 🚀"
        )

    # Default fallback
    return (
        f"📖 Great question about **\"{user_input[:60]}{'...' if len(user_input) > 60 else ''}\"**!\n\n"
        "I'm your AI Study Planner. I can help you with:\n"
        "- 📅 Creating personalized study schedules\n"
        "- 🧠 Recommending proven study techniques\n"
        "- 📝 Exam preparation strategies\n"
        "- 💪 Staying motivated and focused\n\n"
        "*(Connect Claude API in app.py to unlock full AI capabilities!)*"
    )


# ─── Utility Functions ───────────────────────────────────────────────────────

def get_chat_char_count(chat_id: int) -> int:
    """Sum the character lengths of all messages in a chat."""
    db = get_db()
    row = db.execute(
        "SELECT COALESCE(SUM(LENGTH(content)), 0) AS total FROM messages WHERE chat_id = ?",
        (chat_id,)
    ).fetchone()
    return row["total"]


def get_user_chats(user_id: int):
    """Return all chats belonging to a user, newest first."""
    db = get_db()
    return db.execute(
        "SELECT * FROM chats WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    ).fetchall()


def get_chat_messages(chat_id: int):
    """Return all messages for a chat in order."""
    db = get_db()
    return db.execute(
        "SELECT * FROM messages WHERE chat_id = ? ORDER BY id ASC",
        (chat_id,)
    ).fetchall()


def verify_chat_ownership(chat_id: int, user_id: int):
    """Return chat row if it belongs to user, else None."""
    db = get_db()
    return db.execute(
        "SELECT * FROM chats WHERE id = ? AND user_id = ?",
        (chat_id, user_id)
    ).fetchone()


# ─── Routes: Authentication ──────────────────────────────────────────────────

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("All fields are required.", "error")
            return render_template("login.html")

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm_password", "")

        # Validation
        if not username or not password or not confirm:
            flash("All fields are required.", "error")
            return render_template("signup.html")

        if len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
            return render_template("signup.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("signup.html")

        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("signup.html")

        db = get_db()

        # Check uniqueness
        existing = db.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()

        if existing:
            flash("Username already taken. Try another.", "error")
            return render_template("signup.html")

        # Create user
        hashed = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (username, hashed)
        )
        db.commit()

        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        # Auto-create first chat
        now = datetime.utcnow().isoformat()
        db.execute(
            "INSERT INTO chats (user_id, title, created_at) VALUES (?, ?, ?)",
            (user["id"], "Welcome Chat 👋", now)
        )
        db.commit()

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        flash("Account created! Welcome aboard 🎉", "success")
        return redirect(url_for("dashboard"))

    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You've been logged out.", "info")
    return redirect(url_for("login"))


# ─── Routes: Dashboard & Chat ────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    chats = get_user_chats(session["user_id"])
    if chats:
        return redirect(url_for("chat_view", chat_id=chats[0]["id"]))
    return render_template("index.html", chats=[], messages=[], active_chat=None,
                           char_limit=CHAT_CHAR_LIMIT, char_used=0)


@app.route("/chat/<int:chat_id>")
@login_required
def chat_view(chat_id):
    chat = verify_chat_ownership(chat_id, session["user_id"])
    if not chat:
        flash("Chat not found.", "error")
        return redirect(url_for("dashboard"))

    chats    = get_user_chats(session["user_id"])
    messages = get_chat_messages(chat_id)
    char_used = get_chat_char_count(chat_id)

    return render_template(
        "index.html",
        chats=chats,
        messages=messages,
        active_chat=chat,
        char_limit=CHAT_CHAR_LIMIT,
        char_used=char_used
    )


@app.route("/create_chat", methods=["POST"])
@login_required
def create_chat():
    db  = get_db()
    now = datetime.utcnow().isoformat()
    title = request.form.get("title", "").strip() or f"Chat {datetime.utcnow().strftime('%b %d, %H:%M')}"

    db.execute(
        "INSERT INTO chats (user_id, title, created_at) VALUES (?, ?, ?)",
        (session["user_id"], title, now)
    )
    db.commit()

    chat = db.execute(
        "SELECT * FROM chats WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (session["user_id"],)
    ).fetchone()

    return redirect(url_for("chat_view", chat_id=chat["id"]))


@app.route("/delete_chat/<int:chat_id>", methods=["POST"])
@login_required
def delete_chat(chat_id):
    db   = get_db()
    chat = verify_chat_ownership(chat_id, session["user_id"])

    if not chat:
        flash("Chat not found.", "error")
        return redirect(url_for("dashboard"))

    # Delete messages first (FK constraint)
    db.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
    db.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
    db.commit()

    flash("Chat deleted.", "info")
    return redirect(url_for("dashboard"))


@app.route("/rename_chat/<int:chat_id>", methods=["POST"])
@login_required
def rename_chat(chat_id):
    chat = verify_chat_ownership(chat_id, session["user_id"])
    if not chat:
        return jsonify({"success": False, "error": "Not found"}), 404

    new_title = request.json.get("title", "").strip()
    if not new_title:
        return jsonify({"success": False, "error": "Title cannot be empty"}), 400

    db = get_db()
    db.execute("UPDATE chats SET title = ? WHERE id = ?", (new_title, chat_id))
    db.commit()
    return jsonify({"success": True, "title": new_title})


@app.route("/send_message", methods=["POST"])
@login_required
def send_message():
    data    = request.get_json()
    chat_id = data.get("chat_id")
    content = (data.get("message") or "").strip()

    # Validate
    if not chat_id or not content:
        return jsonify({"error": "Invalid request."}), 400

    chat = verify_chat_ownership(chat_id, session["user_id"])
    if not chat:
        return jsonify({"error": "Chat not found."}), 404

    # Check character limit
    char_used = get_chat_char_count(chat_id)
    if char_used + len(content) > CHAT_CHAR_LIMIT:
        return jsonify({"error": "limit_reached", "char_used": char_used}), 400

    db  = get_db()
    now = datetime.utcnow().isoformat()

    # Save user message
    db.execute(
        "INSERT INTO messages (chat_id, role, content, timestamp) VALUES (?, 'user', ?, ?)",
        (chat_id, content, now)
    )
    db.commit()

    # Build history for AI context
    raw_msgs = get_chat_messages(chat_id)
    history  = [{"role": m["role"], "content": m["content"]} for m in raw_msgs]

    # Generate AI response
    ai_text = generate_response(content, history[:-1])  # exclude latest user msg

    # Save AI response
    db.execute(
        "INSERT INTO messages (chat_id, role, content, timestamp) VALUES (?, 'ai', ?, ?)",
        (chat_id, ai_text, datetime.utcnow().isoformat())
    )
    db.commit()

    new_char_used = get_chat_char_count(chat_id)

    return jsonify({
        "response": ai_text,
        "char_used": new_char_used,
        "char_limit": CHAT_CHAR_LIMIT
    })


# ─── Entry Point ─────────────────────────────────────────────────────────────

with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
