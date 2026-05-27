import json
import os
import urllib.parse
import urllib.request

import anthropic
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)


def fetch_wikitext(title: str) -> str | None:
    params = urllib.parse.urlencode({
        "action": "query",
        "titles": title,
        "prop": "revisions",
        "rvprop": "content",
        "rvslots": "main",
        "format": "json",
    })
    url = f"https://en.wikipedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "WikiCitationTool/1.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        data = json.loads(r.read())
    pages = data["query"]["pages"]
    page_id = next(iter(pages))
    if page_id == "-1":
        return None
    rev = pages[page_id]["revisions"][0]
    return rev.get("slots", {}).get("main", {}).get("*") or rev.get("*")


def find_context(wikitext: str, sentence: str) -> dict | None:
    idx = wikitext.find(sentence)
    if idx == -1:
        idx = wikitext.find(sentence[:60])
        if idx == -1:
            return None
        match_end = idx + len(sentence[:60])
    else:
        match_end = idx + len(sentence)

    ctx_start = max(0, idx - 320)
    ctx_end = min(len(wikitext), match_end + 220)
    return {
        "text": wikitext[ctx_start:ctx_end],
        "match_start": idx - ctx_start,
        "match_end": match_end - ctx_start,
    }


def ai_suggest(title, wikitext, headline, newspaper, location, date, clipping_text):
    client = anthropic.Anthropic()
    body = wikitext[:14000] + ("\n[truncated]" if len(wikitext) > 14000 else "")

    prompt = f"""You are helping add newspaper citations to Wikipedia articles.

Wikipedia article: "{title}"

=== WIKITEXT ===
{body}

=== NEWSPAPER CLIPPING ===
Headline: {headline}
Source: {newspaper}{", " + location if location else ""}, {date}
Content: {clipping_text or "(none — use headline only)"}

Find the single best sentence in the wikitext where this clipping should be cited inline. \
The <ref> tag goes immediately after that sentence's closing period.

Return ONLY a JSON object, no prose, no code fences:
{{
  "placement": "inline",
  "ctrl_f_term": "4-8 verbatim words from the target sentence",
  "target_sentence": "full verbatim sentence copied from the wikitext",
  "explanation": "one sentence: exactly what claim this clipping supports",
  "confidence": "high" | "medium" | "low"
}}

If the clipping is too general to support a specific sentence (no clear factual match), return:
{{
  "placement": "further_reading",
  "explanation": "one sentence explaining why it belongs in further reading",
  "confidence": "low"
}}"""

    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json\n"):
            raw = raw[5:]
        raw = raw.rsplit("```", 1)[0]
    return json.loads(raw)


@app.route("/")
def index():
    return send_from_directory(".", "index.html")


@app.route("/api/suggest", methods=["POST"])
def suggest():
    body = request.get_json(force=True)
    title = (body.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Article title is required"}), 400

    try:
        wikitext = fetch_wikitext(title)
    except Exception as e:
        return jsonify({"error": f"Could not fetch Wikipedia article: {e}"}), 502

    if not wikitext:
        return jsonify({"error": f'Article "{title}" not found on Wikipedia'}), 404

    try:
        result = ai_suggest(
            title=title,
            wikitext=wikitext,
            headline=body.get("headline", ""),
            newspaper=body.get("newspaper", ""),
            location=body.get("location", ""),
            date=body.get("date", ""),
            clipping_text=body.get("clipping_text", ""),
        )
    except json.JSONDecodeError as e:
        return jsonify({"error": f"AI returned malformed JSON: {e}"}), 500
    except Exception as e:
        return jsonify({"error": f"AI analysis failed: {e}"}), 500

    if result.get("placement") == "inline" and result.get("target_sentence"):
        result["context"] = find_context(wikitext, result["target_sentence"])

    return jsonify(result)


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("\n  ERROR: ANTHROPIC_API_KEY environment variable not set.\n")
        raise SystemExit(1)
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  Wikipedia × NewspaperArchive running at http://localhost:{port}\n")
    app.run(debug=False, port=port)
