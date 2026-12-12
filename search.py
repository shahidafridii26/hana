"""
search.py — free web search for Ha-na, no API key required.
Uses the ddgs package: pip install ddgs
"""

from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web and return a compact, model-friendly summary.
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        if not results:
            return f"No results found for '{query}'."

        lines = [f"Search results for '{query}':"]
        for i, r in enumerate(results, 1):
            title = r.get("title", "No title")
            body = r.get("body", "")
            href = r.get("href", "")
            lines.append(f"{i}. {title} — {body} (Source: {href})")

        return "\n".join(lines)

    except Exception as e:
        return f"[Search failed: {e}]"