# Hana

Hana is a persona chatbot: a tsundere character defined in an Ollama Modelfile and run on a local model. She is text-only and talks to one user.

## Status

Work in progress. The persona prompt has been revised several times. The test harness and results are not written yet, so this README makes no claims about measured quality.

## Project files

- `Modelfile`: the persona prompt (SYSTEM block) and sampling parameters (temperature 0.4, top_p 0.9).
- `hana_core.py`: memory, keyword-based history retrieval, and model calls.
- `hana_app.py`: terminal chat front end.
- `hana_gui.py`: tkinter chat window.
- `server.py` and `index.html`: Flask web UI.
- `search.py`: web search through `ddgs`, used when Hana asks for it.
- `dataset.jsonl`: example chat data. Not used by the current code or Modelfile.
- `Requirements.txt`: Python dependencies.

## Setup

1. Install Ollama and make sure it is running.
2. Build the model from the Modelfile:
