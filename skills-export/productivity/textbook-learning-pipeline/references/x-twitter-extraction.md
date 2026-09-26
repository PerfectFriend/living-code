# X/Twitter Content Extraction Reference

## Method Selection Flow

```
web_extract(x.com/...)          → often login-wall/network_error
fixupx.com + parse page         → PRIMARY (see below: TWO text locations)
api.vxtwitter.com               → metadata always, text truncated ~153 chars
direct x.com fetch              → last resort, huge remix-context JSON
Jina r.jina.ai                  → DEPRECATED (403 as of 2026-08-26)
Nitter mirrors                  → DEAD (nitter.net offline Aug 24 2026, X Corp takedown)
```

## PRIMARY: fixupx.com — TWO text locations, both needed

Request `https://fixupx.com/<user>/status/<id>` with a browser User-Agent.

### Location A: `bodyText` in inline `<script>` (try FIRST, but KNOW ITS LIMIT)

```python
inline = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
for s in inline:
    m = re.search(r'bodyText["\s]*:["\s]*"([^"]+)"', s)
    if m:
        text = m.group(1).replace('\\n', '\n').replace('\\"', '"')
```

⚠️ **CORRECTED 2026-08-26: `bodyText` is NOT the full text for long tweets.**
Verified on a 10-item list tweet: `bodyText` truncated after ~item 3
(meta `og:description` even earlier, ~2 items; vxtwitter API ~1 item).
The old claim "bodyText contains the FULL tweet text" is FALSE for tweets
longer than ~400 chars.

### Location B: rendered HTML spans (RECOVERS THE FULL TEXT)

The same fixupx page renders the complete tweet as visible styled spans
(e.g. `<span ...>4. Aider\n   AI pair programmer...</span>`). When bodyText
is truncated, recover items from Location B:

```python
# 1) Strip tags into text blocks
blocks = re.findall(r'>([^<>]{30,400})<', html)
from html import unescape
clean = [unescape(b).strip() for b in blocks]

# 2) Or keyword-window extraction: find each expected token, take a wide
#    window, strip tags, then regex out the item description:
idx = html.find("Aider")            # any known item name
snippet = html[max(0,idx-100):idx+500]
desc = re.sub(r'<[^>]+>', '\n', snippet)
desc = re.sub(r'\s+', ' ', unescape(desc))
after = re.search(rf'{token}\s*\n?\s*(.*?)(?=\n?\s*\d+\.|$)', desc, re.DOTALL)
```

Works for numbered lists (1️⃣…7️⃣, "1." … "10.") and GitHub-link digests:
`github\.com/<owner>/<repo>` matches over the raw HTML give every repo URL
even when prose is truncated.

## Metadata (works even when text is truncated)

```bash
curl -s "https://api.vxtwitter.com/<user>/status/<id>"
```
JSON: author, date, likes/RT/replies, `mediaURLs` (full-size image URLs —
feed to vision model when text alone is insufficient), `text` (≤153 chars).

## GitHub URLs (separate path)

```python
url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
headers = {"Accept": "application/vnd.github.v3.raw"}
content = requests.get(url, headers=headers, timeout=15).text
```
Repo stats: plain GET `api.github.com/repos/{owner}/{repo}` → stars/forks/
language/description/pushed_at/archived in one call.

## Notes

- Tweet IDs > 19 digits are invalid (int64 max) — check length before requesting.
- Long tweets (>~400 chars): ALWAYS plan for Location B; do not trust bodyText.
- Images in tweet = often the actual content (list posts): pull `mediaURLs[0]`
  through vision analysis if HTML recovery fails.

*Updated 2026-08-26 (second pass): bodyText truncation discovered; rendered-
span recovery method added. First pass 2026-08-26: fixupx primary, Jina/Nitter deprecated.*
