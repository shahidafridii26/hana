"""
hana_app.py — terminal front-end for Hana. Uses hana_core.py for the actual
memory/model logic. Kept simple for text-only use in a terminal window.
"""

from hana_core import get_hana_reply, get_hana_reply_with_manual_search


def chat_with_hana():
    print("=== Hana Online (terminal mode) ===")
    print("Type your message below.")
    print("Type '/search <query>' to have her search the web. Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Hana: Fine. Go get some rest.")
            break

        if user_input.strip().lower().startswith("/search "):
            query = user_input.strip()[len("/search "):].strip()
            print(f"[Searching: {query}...]")
            try:
                reply = get_hana_reply_with_manual_search(user_input, query)
            except Exception as e:
                print(f"\nHana: [Error talking to model: {e}]\n")
                continue
            print(f"\nHana: {reply}\n")
            continue

        try:
            reply = get_hana_reply(user_input)
        except Exception as e:
            print(f"\nHana: [Error talking to model: {e}]")
            print("Did you run `ollama create hana -f Modelfile`? Check the model name matches.\n")
            continue

        print(f"\nHana: {reply}\n")


if __name__ == "__main__":
    chat_with_hana()