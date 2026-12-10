"""Rebuilds the repo list section of README.md from the GitHub API.

Fills everything between <!--START_SECTION:repos--> and <!--END_SECTION:repos-->.
Skips forks, archived repos, and the profile repo itself.
"""
import json
import os
import re
import urllib.request

USER = os.environ.get("GH_USER", "PorkSandwitch")
TOKEN = os.environ.get("GH_TOKEN", "")
README = "README.md"

START = "<!--START_SECTION:repos-->"
END = "<!--END_SECTION:repos-->"

CARD = (
    "https://github-readme-stats.vercel.app/api/pin/"
    "?username={user}&repo={repo}&hide_border=true&bg_color=0d1117"
    "&title_color=A371F7&text_color=c9d1d9&icon_color=1f6feb"
)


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
            f"?per_page=100&page={page}&sort=pushed&type=owner"
        )
        if not batch:
            break
        repos += batch
        page += 1
    keep = [
        r for r in repos
        if not r["fork"] and not r["archived"] and r["name"].lower() != USER.lower()
    ]
    keep.sort(key=lambda r: (-r["stargazers_count"], r["pushed_at"]), reverse=False)
    keep.sort(key=lambda r: r["pushed_at"], reverse=True)
    return keep


def build(repos):
    if not repos:
        return "<p align=\"center\">No public repositories yet.</p>"

    # Visual grid: two cards per row
    rows = []
    for i in range(0, len(repos), 2):
        cells = []
        for r in repos[i:i + 2]:
            img = CARD.format(user=USER, repo=r["name"])
            cells.append(
                f'<td width="50%" align="center">'
                f'<a href="{r["html_url"]}"><img src="{img}" alt="{r["name"]}" /></a>'
                f"</td>"
            )
        if len(cells) == 1:
            cells.append('<td width="50%"></td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    grid = '<div align="center">\n<table>\n' + "\n".join(rows) + "\n</table>\n</div>"

    # Plain-text list (searchable text for search engines)
    lines = []
    for r in repos:
        desc = (r["description"] or "").strip()
        lang = r["language"] or "n/a"
        stars = r["stargazers_count"]
        line = f"- 📦 [**{r['name']}**]({r['html_url']})"
        if desc:
            line += f" - {desc}"
        line += f" · `{lang}` · ⭐ {stars}"
        lines.append(line)
    text = (
        "<details>\n<summary><b>📋 Full list (" + str(len(repos)) + " repositories)</b></summary>\n\n"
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
