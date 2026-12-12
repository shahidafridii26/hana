"""
hana_gui.py — Hana desktop companion, text-only window.

Simple tkinter chat window: type a message, see her reply in a scrollable log.
No voice, no mic, no screen-checking. Also supports /search <query>.

Run with:  python hana_gui.py
"""

import threading
import tkinter as tk
from tkinter import scrolledtext

from hana_core import get_hana_reply, get_hana_reply_with_manual_search


class HanaGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Hana")
        self.root.geometry("480x640")
        self.root.configure(bg="#0d1117")

        self._build_ui()
        self._log_system("Ready. Type a message below, or '/search <query>' to search the web.")

    # ---------- UI ----------
    def _build_ui(self):
        header = tk.Label(
            self.root, text="Hana", font=("Segoe UI", 18, "bold"),
            bg="#0d1117", fg="#39d3bb"
        )
        header.pack(pady=(12, 0))

        self.status_label = tk.Label(
            self.root, text="", font=("Segoe UI", 9),
            bg="#0d1117", fg="#8b949e"
        )
        self.status_label.pack(pady=(0, 8))

        self.chat_log = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, bg="#161b22", fg="#e6edf3",
            font=("Segoe UI", 11), bd=0, padx=10, pady=10
        )
        self.chat_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 8))
        self.chat_log.configure(state=tk.DISABLED)

        input_frame = tk.Frame(self.root, bg="#0d1117")
        input_frame.pack(fill=tk.X, padx=10, pady=(0, 12))

        self.text_input = tk.Entry(
            input_frame, font=("Segoe UI", 11), bg="#21262d", fg="#e6edf3",
            insertbackground="#e6edf3", bd=0
        )
        self.text_input.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        self.text_input.bind("<Return>", self._on_text_submit)

        send_btn = tk.Button(
            input_frame, text="Send", command=self._on_text_submit,
            bg="#39d3bb", fg="#0d1117", bd=0, font=("Segoe UI", 10, "bold"),
            activebackground="#2fb8a3", padx=14
        )
        send_btn.pack(side=tk.LEFT)

    def _set_status(self, text):
        self.root.after(0, lambda: self.status_label.config(text=text))

    def _log(self, speaker, text, color):
        def append():
            self.chat_log.configure(state=tk.NORMAL)
            self.chat_log.insert(tk.END, f"{speaker}: ", ("speaker",))
            self.chat_log.tag_config("speaker", foreground=color, font=("Segoe UI", 11, "bold"))
            self.chat_log.insert(tk.END, f"{text}\n\n")
            self.chat_log.configure(state=tk.DISABLED)
            self.chat_log.see(tk.END)
        self.root.after(0, append)

    def _log_user(self, text):
        self._log("You", text, "#58a6ff")

    def _log_hana(self, text):
        self._log("Hana", text, "#39d3bb")

    def _log_system(self, text):
        self._log("System", text, "#8b949e")

    # ---------- Input handling ----------
    def _on_text_submit(self, event=None):
        text = self.text_input.get().strip()
        if not text:
            return
        self.text_input.delete(0, tk.END)
        threading.Thread(target=self._handle_user_message, args=(text,), daemon=True).start()

    def _handle_user_message(self, text):
        self._log_user(text)
        self._set_status("Thinking...")

        try:
            if text.lower().startswith("/search "):
                query = text[len("/search "):].strip()
                self._set_status(f"Searching: {query}...")
                reply = get_hana_reply_with_manual_search(text, query)
            else:
                reply = get_hana_reply(text)
        except Exception as e:
            reply = f"[Error talking to model: {e}] Check that Ollama is running and the 'hana' model exists."

        self._log_hana(reply)
        self._set_status("")


if __name__ == "__main__":
    root = tk.Tk()
    app = HanaGUI(root)
    root.mainloop()