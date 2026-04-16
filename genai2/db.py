import os
import psycopg2
from psycopg2.extras import RealDictCursor
import json
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = int(os.getenv("POSTGRES_PORT", 5432))
DB_NAME = os.getenv("POSTGRES_DB", "postgres")
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "password123")

conn = None

# ================= DATABASE INITIALIZATION =================
def init_db():
    global conn

    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )

    conn.autocommit = True

    with conn.cursor() as cur:
        # CHAT HISTORY
        cur.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id SERIAL PRIMARY KEY,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            refs JSONB,
            confidence REAL DEFAULT 0.0,
            rating INT CHECK (rating BETWEEN 1 AND 5),
            comment TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # TODOS
        cur.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id SERIAL PRIMARY KEY,
            task TEXT,
            deadline DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # NOTES
        cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id SERIAL PRIMARY KEY,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # CONTENT
        cur.execute("""
        CREATE TABLE IF NOT EXISTS content_history (
            id SERIAL PRIMARY KEY,
            topic TEXT,
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # CHATBOT
        cur.execute("""
        CREATE TABLE IF NOT EXISTS chatbot_history (
            id SERIAL PRIMARY KEY,
            question TEXT,
            answer TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)


# ================= CHAT FUNCTIONS =================
def save_chat(question, answer, references, confidence=0.0, rating=None, comment=None):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO chat_history
            (question, answer, refs, confidence, rating, comment)
            VALUES (%s,%s,%s,%s,%s,%s)
            """,
            (question, answer, json.dumps(references), confidence, rating, comment)
        )


def load_chat():
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
        SELECT question, answer, refs, confidence, rating, comment, created_at
        FROM chat_history
        ORDER BY created_at
        """)

        rows = cur.fetchall()

    for r in rows:
        r["refs"] = r["refs"] or []

    return rows


def clear_chat():
    with conn.cursor() as cur:
        cur.execute("DELETE FROM chat_history")


# ================= FEEDBACK =================
def save_feedback(question, answer, rating, comment=""):
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE chat_history
            SET rating=%s, comment=%s
            WHERE question=%s AND answer=%s
            """,
            (rating, comment, question, answer)
        )


def load_feedback():
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
        SELECT question, answer, rating, comment, created_at
        FROM chat_history
        WHERE rating IS NOT NULL
        ORDER BY created_at DESC
        """)
        return cur.fetchall()


# ================= TODO =================
def save_todo(task, deadline):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO todos (task, deadline)
            VALUES (%s,%s)
            """,
            (task, deadline)
        )


def load_todos():
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
        SELECT task, deadline, created_at
        FROM todos
        ORDER BY created_at DESC
        """)
        return cur.fetchall()


def delete_todo(task):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM todos WHERE task=%s", (task,))


# ================= NOTES =================
def save_note(note):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO notes (note) VALUES (%s)",
            (note,)
        )


def load_notes():
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
        SELECT note, created_at
        FROM notes
        ORDER BY created_at DESC
        """)
        return cur.fetchall()


def delete_note(note):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE note=%s", (note,))


# ================= CONTENT =================
def save_content(topic, content):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO content_history (topic, content)
            VALUES (%s,%s)
            """,
            (topic, content)
        )


def load_content():
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
        SELECT topic, content, created_at
        FROM content_history
        ORDER BY created_at DESC
        """)
        return cur.fetchall()


# ================= CHATBOT =================
def save_chatbot(question, answer):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO chatbot_history (question, answer)
            VALUES (%s,%s)
            """,
            (question, answer)
        )


def load_chatbot():
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
        SELECT question, answer, created_at
        FROM chatbot_history
        ORDER BY created_at DESC
        """)
        return cur.fetchall()