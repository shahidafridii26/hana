"""
server.py — tiny local backend for Hana's web UI.
Only job: receive a message from the browser, call hana_core.py, return her reply.
All visual design lives in index.html — this file has zero UI logic.

Run with: python server.py
Then it opens http://localhost:5000 automatically in your browser.
"""

import webbrowser
import threading

from flask import Flask, request, jsonify, send_from_directory
import ollama as ollama_client

from hana_core import get_hana_reply, get_hana_reply_with_manual_search

app = Flask(__name__, static_folder=".", static_url_path="")


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/api/status")
def status():
    try:
        ollama_client.list()
        return jsonify({"online": True})
    except Exception:
        return jsonify({"online": False})


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_input = (data or {}).get("message", "").strip()

    if not user_input:
        return jsonify({"reply": "..."}), 400

    try:
        if user_input.lower().startswith("/search "):
            query = user_input[len("/search "):].strip()
            reply = get_hana_reply_with_manual_search(user_input, query)
        else:
            reply = get_hana_reply(user_input)
    except Exception as e:
        reply = f"[Error talking to model: {e}] Check that Ollama is running and the 'hana' model exists."

    return jsonify({"reply": reply})


def open_browser():
    webbrowser.open_new("http://localhost:5000")


if __name__ == "__main__":
    threading.Timer(1.0, open_browser).start()
    app.run(port=5000, debug=False)