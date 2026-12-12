"""
hana_core.py — Hana's brain: memory, context retrieval, resume parsing, and model calls.
No input/output logic lives here (no input(), no print(), no mic/speaker) —
that's handled by whichever front-end imports this (terminal script or GUI).
"""

import datetime
import json
import os
import requests
import ollama
import PyPDF2

from search import web_search

MEMORY_FILE = "memory.json"
MODEL_NAME = "hana"          # <-- must match `ollama create hana -f Modelfile`
MAX_STORED_HISTORY = 1000    # cap how much chat history is saved to disk
RECENT_CONTEXT_MESSAGES = 10 # always-included most recent messages (keeps replies fast)
RETRIEVED_CONTEXT_MESSAGES = 6  # older messages pulled in only if relevant to current input
SEARCH_TRIGGER = "SEARCH:"

# Global cache for the resume text to prevent reading from disk on every single turn
CACHED_RESUME_TEXT = None

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "i", "you", "me", "my",
    "your", "to", "and", "or", "of", "in", "on", "for", "it", "that", "this",
    "do", "did", "does", "what", "how", "why", "can", "im", "i'm", "so",
    "not", "with", "at", "be", "have", "has", "just", "like", "know", "get",
}


def load_resume_context():
    """Loads and caches PDF resume text in memory once to keep processing fast."""
    global CACHED_RESUME_TEXT
    if CACHED_RESUME_TEXT is not None:
        return CACHED_RESUME_TEXT

    folder_path = os.path.dirname(os.path.abspath(__file__))
    pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        CACHED_RESUME_TEXT = ""
        return CACHED_RESUME_TEXT
    
    pdf_path = os.path.join(folder_path, pdf_files[0])
    extracted_text = ""
    try:
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    extracted_text += text + "\n"
    except Exception:
        CACHED_RESUME_TEXT = ""
        return CACHED_RESUME_TEXT
        
    CACHED_RESUME_TEXT = extracted_text.strip()
    return CACHED_RESUME_TEXT


def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    return {"health_notes": [], "user_facts": [], "chat_history": []}


user_memory = load_memory()


def save_memory():
    user_memory["chat_history"] = user_memory["chat_history"][-MAX_STORED_HISTORY:]
    with open(MEMORY_FILE, "w") as f:
        json.dump(user_memory, f, indent=2)


_weather_cache = {"value": "Unknown", "fetched_at": None}
WEATHER_CACHE_MINUTES = 30


def get_temperature():
    now = datetime.datetime.now()
    cached_time = _weather_cache["fetched_at"]
    if cached_time and (now - cached_time).total_seconds() < WEATHER_CACHE_MINUTES * 60:
        return _weather_cache["value"]

    try:
        res = requests.get("https://wttr.in/?format=%t", timeout=3)
        _weather_cache["value"] = res.text.strip()
        _weather_cache["fetched_at"] = now
    except Exception:
        _weather_cache["value"] = "Unknown"
        _weather_cache["fetched_at"] = now

    return _weather_cache["value"]


def get_relevant_history(user_input, recent_slice):
    """Keyword-overlap search over full stored history for older, relevant
    messages not already in recent_slice. No embeddings, stays fast at 1000+."""
    input_words = {
        w.strip(".,!?\"'") for w in user_input.lower().split()
        if w.strip(".,!?\"'") not in STOPWORDS and len(w) > 2
    }
    if not input_words:
        return []

    older_history = (
        user_memory["chat_history"][:-len(recent_slice)] if recent_slice
        else user_memory["chat_history"]
    )

    scored = []
    for msg in older_history:
        msg_words = {
            w.strip(".,!?\"'") for w in msg["content"].lower().split()
            if w.strip(".,!?\"'") not in STOPWORDS and len(w) > 2
        }
        overlap = len(input_words & msg_words)
        if overlap > 0:
            scored.append((overlap, msg))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [msg for _, msg in scored[:RETRIEVED_CONTEXT_MESSAGES]]


def build_context_note(user_input=""):
    """Dynamic context note — attaches resume data only when relevant to save processing speed."""
    now = datetime.datetime.now()
    current_time = now.strftime("%I:%M %p")
    hour = now.hour
    temp = get_temperature()

    note = f"[Background context — Time: {current_time}. Local Temp: {temp}.]"
    if 1 <= hour <= 3:
        note += " [If relevant, you could note it's late (1-3 AM) — but don't make this the whole reply.]"
    elif 4 <= hour <= 6:
        note += " [If relevant, you could ask if they slept — but don't make this the whole reply.]"

    health_ctx = ", ".join(user_memory["health_notes"][-5:]) if user_memory["health_notes"] else None
    facts_ctx = ", ".join(user_memory["user_facts"][-5:]) if user_memory["user_facts"] else None

    if health_ctx:
        note += f" [Recent health notes: {health_ctx}.]"
    if facts_ctx:
        note += f" [Known facts: {facts_ctx}.]"

    # Attach resume text only if input contains personal background keywords
    resume_keywords = ["name", "resume", "project", "education", "degree", "experience", "skill", "who am i", "about me", "my"]
    if any(kw in user_input.lower() for kw in resume_keywords):
        resume_text = load_resume_context()
        if resume_text:
            note += f" [USER RESUME DATA: {resume_text}]"

    return note


def get_hana_reply(user_input):
    """
    Core turn function: takes user input, returns Hana's text reply.
    """
    messages = []

    recent = user_memory["chat_history"][-RECENT_CONTEXT_MESSAGES:]

    relevant = get_relevant_history(user_input, recent)
    if relevant:
        messages.append({
            "role": "user",
            "content": "[Relevant past context, for your memory only — don't quote this verbatim]: "
                       + " | ".join(f"{m['role']}: {m['content']}" for m in relevant)
        })

    messages.extend(recent)

    search_note = (
        " [If you need current/real-world info you don't know to answer this "
        "properly, respond with ONLY this on its own line: SEARCH: <query>]"
    )
    user_msg = f"{user_input}{search_note} {build_context_note(user_input)}"
    messages.append({"role": "user", "content": user_msg})
    user_memory["chat_history"].append({"role": "user", "content": user_input})

    if any(word in user_input.lower() for word in
           ["tired", "headache", "sick", "sleepy", "didn't sleep", "fever", "exhausted"]):
        user_memory["health_notes"].append(
            f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}] {user_input}"
        )

    response = ollama.chat(model=MODEL_NAME, messages=messages)
    hana_reply = response['message']['content']

    # Automatic search: Hana asked to look something up herself
    if hana_reply.strip().startswith(SEARCH_TRIGGER):
        query = hana_reply.strip()[len(SEARCH_TRIGGER):].strip()
        search_results = web_search(query)

        follow_up_messages = messages + [
            {"role": "assistant", "content": hana_reply},
            {
                "role": "user",
                "content": (
                    f"[Search results for '{query}']: {search_results}\n\n"
                    f"Now answer my original question using this info, in your normal voice."
                ),
            },
        ]
        response = ollama.chat(model=MODEL_NAME, messages=follow_up_messages)
        hana_reply = response['message']['content']

    user_memory["chat_history"].append({"role": "assistant", "content": hana_reply})
    save_memory()

    return hana_reply


def get_hana_reply_with_manual_search(user_input, query):
    """
    Manual search path: user explicitly ran /search <query>.
    """
    search_results = web_search(query)

    messages = []
    recent = user_memory["chat_history"][-RECENT_CONTEXT_MESSAGES:]
    messages.extend(recent)

    context_note = build_context_note(user_input)
    messages.append({
        "role": "user",
        "content": (
            f"Answer this using the info below, in your normal voice: {user_input}\n\n"
            f"I searched '{query}' and found: {search_results}\n\n"
            f"{context_note}"
        )
    })

    user_memory["chat_history"].append({
        "role": "user",
        "content": f"[Manual search: {query}] {user_input}"
    })

    response = ollama.chat(model=MODEL_NAME, messages=messages)
    hana_reply = response['message']['content']

    user_memory["chat_history"].append({"role": "assistant", "content": hana_reply})
    save_memory()

    return hana_reply