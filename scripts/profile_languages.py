"""Refresh the profile language charts from GitHub's public language totals."""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

OWNER = "visa1999"
API = "https://api.github.com"
HERE = Path(__file__).resolve().parents[1]
THEMES = {
    "light": ("#f8faff", "#cbd7ec", "#19233c", "#466080", "#e2eaf5"),
    "dark": ("#10162b", "#3a496a", "#f1f5ff", "#aabbd5", "#263458"),
}
COLORS = ["#9467e9", "#2aa99a", "#db8e30", "#4588d9", "#dc688f", "#8698b4"]

def get(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "visa1999-profile-language-chart",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    with urlopen(Request(API + path, headers=headers), timeout=30) as response:
        return json.load(response)

def statistics():
    totals = Counter()
    repo_count = 0
    for page in range(1, 21):
        repos = get(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        for repo in repos:
            if repo["fork"] or repo["archived"] or repo["private"] or repo["name"].lower() == OWNER:
                continue
            sizes = get(f"/repos/{OWNER}/{quote(repo['name'], safe='')}/languages")
            if sizes:
                totals.update(sizes)
                repo_count += 1
        if len(repos) < 100:
            return totals, repo_count
    raise RuntimeError("Repository pagination limit reached; refusing to publish partial totals.")

def render(totals, repo_count, date, theme):
    bg, edge, ink, muted, track = theme
    rankings = sorted(totals.items(), key=lambda item: (-item[1], item[0].lower()))
    total = sum(totals.values())
    segments = rankings[:5]
    if len(rankings) > 5:
        segments.append(("Other languages", sum(value for _, value in rankings[5:])))
    h = 161 + 31 * max(1, (len(segments) + 1) // 2)
    detail = ", ".join(f"{name} {value / total:.1%}" for name, value in segments)
    output = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{h}" viewBox="0 0 900 {h}" role="img" aria-labelledby="title desc">',
        '<title id="title">Programming languages on GitHub</title>',
        f'<desc id="desc">Share of code by file size across {repo_count} public original repositories. {escape(detail)}. Refreshed {date} UTC.</desc>',
        f'<defs><clipPath id="bar"><rect x="30" y="99" width="840" height="14" rx="7"/></clipPath></defs>',
        f'<rect x="1" y="1" width="898" height="{h-2}" rx="22" fill="{bg}" stroke="{edge}" stroke-width="2"/>',
        '<g font-family="system-ui, Segoe UI, sans-serif">',
        f'<text x="30" y="42" fill="{ink}" font-size="24" font-weight="700">Programming languages</text>',
        f'<text x="30" y="70" fill="{muted}" font-size="16">Share of code by file size · {repo_count} public repositories</text>',
        f'<rect x="30" y="99" width="840" height="14" rx="7" fill="{track}"/>',
    ]
    offset = 30.0
    for i, (name, count) in enumerate(segments):
        width = 840 * count / total
        output.append(f'<rect x="{offset:.3f}" y="99" width="{width:.3f}" height="14" fill="{COLORS[i]}" clip-path="url(#bar)"/>')
        offset += width
        x, y = 30 + 430 * (i % 2), 145 + 31 * (i // 2)
        percentage = "<0.1%" if count / total < 0.001 else f"{count / total:.1%}"
        output.extend([
            f'<circle cx="{x+5}" cy="{y-5}" r="5" fill="{COLORS[i]}"/>',
            f'<text x="{x+19}" y="{y}" fill="{ink}" font-size="17" font-weight="650">{escape(name)}</text>',
            f'<text x="{x+405}" y="{y}" text-anchor="end" fill="{muted}" font-size="17">{escape(percentage)}</text>',
        ])
    if not segments:
        output.append(f'<text x="30" y="137" fill="{muted}" font-size="15">No language data is available yet.</text>')
    output.append(f'<text x="870" y="{h-15}" text-anchor="end" fill="{muted}" font-size="12">Updated {date} UTC</text>')
    output.append("</g></svg>")
    return "\n".join(output) + "\n"

if __name__ == "__main__":
    sizes, count = statistics()
    today = datetime.now(timezone.utc).date().isoformat()
    (HERE / "assets").mkdir(exist_ok=True)
    for key, palette in THEMES.items():
        (HERE / "assets" / f"languages-{key}.svg").write_text(
            render(sizes, count, today, palette), encoding="utf-8"
        )
    print(f"{count} public repositories: {dict(sizes)}")
