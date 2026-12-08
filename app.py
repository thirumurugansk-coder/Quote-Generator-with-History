import os
import sqlite3
from datetime import datetime, timezone

import requests
from flask import Flask, jsonify, render_template

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "quotes.db")
QUOTES_API_URL = "https://dummyjson.com/quotes/random"
API_TIMEOUT_SECONDS = 8


def get_db_connection():
    connection = sqlite3.connect(DATABASE, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    """Create the quote history table if it does not already exist."""
    with get_db_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS quote_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                author TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                UNIQUE(text, author)
            )
        """)


def get_recent_quotes(limit=10):
    """Return the newest saved quotes first."""
    with get_db_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, text, author, fetched_at
            FROM quote_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def fetch_quote_from_api():
    """Fetch one quote from the external API with a network timeout."""
    response = requests.get(QUOTES_API_URL, timeout=API_TIMEOUT_SECONDS)
    response.raise_for_status()
    data = response.json()

    quote_text = data.get("quote")
    author = data.get("author")

    if not isinstance(quote_text, str) or not quote_text.strip():
        raise ValueError("The quotes service returned an invalid quote.")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("The quotes service returned an invalid author.")

    return quote_text.strip(), author.strip()


def save_quote(quote_text, author):
    """
    Save a quote only once.
    Returns True if inserted, False if the same quote and author already exist.
    """
    fetched_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    with get_db_connection() as connection:
        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO quote_history (text, author, fetched_at)
            VALUES (?, ?, ?)
            """,
            (quote_text, author, fetched_at)
        )
    return cursor.rowcount == 1


@app.route("/")
def home():
    return render_template("index.html", quotes=get_recent_quotes())


@app.post("/new-quote")
def new_quote():
    """Fetch a quote, save it if it is new, and return it as JSON."""
    try:
        quote_text, author = fetch_quote_from_api()
        inserted = save_quote(quote_text, author)

        if inserted:
            message = "A new quote has been added to your history."
        else:
            message = "You've already saved this quote. Your history was not duplicated."

        return jsonify({
            "success": True,
            "quote": {"text": quote_text, "author": author},
            "saved": inserted,
            "message": message,
            "history": get_recent_quotes()
        }), 200

    except requests.exceptions.Timeout:
        return jsonify({
            "success": False,
            "message": "The quotes service is taking too long to respond. Please try again."
        }), 502
    except requests.exceptions.RequestException:
        return jsonify({
            "success": False,
            "message": "We couldn't connect to the quotes service. Please try again later."
        }), 502
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "The quotes service returned unexpected data. Please try again."
        }), 502


@app.get("/history")
def history():
    """Optional JSON endpoint for the latest ten saved quotes."""
    return jsonify(get_recent_quotes()), 200


initialize_database()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
