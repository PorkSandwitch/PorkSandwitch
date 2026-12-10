"""Rebuilds the repo list section of README.md from the GitHub API.

Fills everything between <!--START_SECTION:repos--> and <!--END_SECTION:repos-->.
Includes forks and archived repos (with a badge). Skips only the profile repo.
Uses only shields.io badges, so nothing depends on flaky card services.
"""
import json
import os
import re
import urllib.parse
import urllib.request

USER = os.environ.get("GH_USER", "PorkSandwitch")
TOKEN = os.environ.get("GH_TOKEN", "")
README = "README.md"

START = "<!--START_SECTION:repos-->"
END = "<!--END_SECTION:repos-->"

LANG_COLORS = {
    "JavaScript": "F7DF1E",
    "TypeScript": "3178C6",
    "Kotlin": "7F52FF",
    "Java": "ED8B00",
    "Python": "3776AB",
    "HTML": "E34F26",
    "CSS": "1572B6",
    "Shell": "4EAA25",
    "C": "A8B9CC",
    "C++": "00599C",
    "Go": "00ADD8",
    "Rust": "DEA584",
}
DARK_TEXT = {"JavaScript", "C", "Rust"}


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def fetch_repos():
    repos, page = [], 1
    while True:
        batch = api(
            f"https://api.github.com/users/{USER}/repos"
            f"?per_page=100&page={page}&type=owner"
        )
        if not batch:
            break
        repos += batch
        page += 1
    keep = [r for r in repos if r["name"].lower() != USER.lower()]
    keep.sort(key=lambda r: r["pushed_at"], reverse=True)
    return keep


def esc(text):
    """Escape text for a shields.io static badge path."""
    return urllib.parse.quote(text.replace("-", "--").replace("_", "__"), safe="")


def badge(label, color, logo_color="white", text_color=None):
    url = f"https://img.shields.io/badge/{esc(label)}-{color}?style=flat-square"
    if text_color:
        url += f"&labelColor={color}&color={color}"
    return url


def lang_badge(lang):
    color = LANG_COLORS.get(lang, "8957e5")
    text = "black" if lang in DARK_TEXT else "white"
    return (
        f'<img src="https://img.shields.io/badge/{esc(lang)}-{color}'
        f'?style=flat-square&logoColor={text}" alt="{lang}" />'
    )


def card(r):
    name, url = r["name"], r["html_url"]
    desc = (r["description"] or "No description yet.").strip()
    desc = desc.replace("<", "&lt;").replace(">", "&gt;")
    base = f"{USER}/{name}"
    badges = []
    if r["language"]:
        badges.append(lang_badge(r["language"]))
    badges.append(
        f'<img src="https://img.shields.io/github/stars/{base}'
        f'?style=flat-square&color=1f6feb&labelColor=0d1117" alt="stars" />'
    )
    badges.append(
        f'<img src="https://img.shields.io/github/last-commit/{base}'
        f'?style=flat-square&color=8957e5&labelColor=0d1117" alt="last commit" />'
    )
    if r["fork"]:
        badges.append(
            '<img src="https://img.shields.io/badge/fork-30363d?style=flat-square" alt="fork" />'
        )
    if r["archived"]:
        badges.append(
            '<img src="https://img.shields.io/badge/archived-6e7681?style=flat-square" alt="archived" />'
        )
    return (
        '<td width="50%" valign="top">\n'
        f'<h3><a href="{url}">📦 {name}</a></h3>\n'
        f"<p>{desc}</p>\n"
        f'<p>{" ".join(badges)}</p>\n'
        f'<a href="{url}"><img src="https://img.shields.io/badge/View%20repo%20%E2%86%92-1f6feb?style=for-the-badge&labelColor=0d1117" alt="View {name}" /></a>\n'
        "</td>"
    )


def build(repos):
    if not repos:
        return '<p align="center">No public repositories yet.</p>'

    rows = []
    for i in range(0, len(repos), 2):
        cells = [card(r) for r in repos[i:i + 2]]
        if len(cells) == 1:
            cells.append('<td width="50%"></td>')
        rows.append("<tr>\n" + "\n".join(cells) + "\n</tr>")
    grid = '<div align="center">\n<table>\n' + "\n".join(rows) + "\n</table>\n</div>"

    lines = []
    for r in repos:
        desc = (r["description"] or "").strip()
        lang = r["language"] or "n/a"
        line = f"- 📦 [**{r['name']}**]({r['html_url']})"
        if desc:
            line += f" - {desc}"
        line += f" · `{lang}` · ⭐ {r['stargazers_count']}"
        if r["fork"]:
            line += " · fork"
        lines.append(line)
    text = (
        f"<details>\n<summary><b>📋 Full list ({len(repos)} repositories)</b></summary>\n\n"
        + "\n".join(lines)
        + "\n\n</details>"
    )
    return grid + "\n\n" + text


def main():
    repos = fetch_repos()
    block = f"{START}\n{build(repos)}\n{END}"
    with open(README, encoding="utf-8") as f:
        content = f.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    new = pattern.sub(lambda _: block, content)
    if new != content:
        with open(README, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"Updated README with {len(repos)} repos")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
