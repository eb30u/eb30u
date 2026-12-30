"""Builds assets/activity.svg from real GitHub data."""
import json, os, urllib.request
from html import escape

QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount
  languages(first:20){edges{size node{name}}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": "eb30u"}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req) as r:
        out = json.load(r)
    if "errors" in out:
        raise SystemExit(out["errors"])
    return out["data"]["user"]

def text(x, y, s, size, fill="#fff", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{escape(str(s))}</text>'

def render(u, mobile=False):
    c, repos = u["contributionsCollection"], u["repositories"]
    stats = [("Contributions · past year", c["contributionCalendar"]["totalContributions"]),
             ("Commits · past year", c["totalCommitContributions"]),
             ("Pull requests · past year", c["totalPullRequestContributions"]),
             ("Public repositories", repos["totalCount"]),
             ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"]))]
    b = ""
    for i, (label, value) in enumerate(stats):
        y = 52 + i * 42
        b += text(40, y, label, 21, "#c5caed") + text(520, y, f"{value:,}", 26, "#81e5db", extra='text-anchor="end" font-weight="700"')
    summary, b = b, ''
    langs = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    colors = ["#81e5db", "#b2abff", "#ffc184", "#f29dc7", "#88bdfb"]
    for i, (name, size) in enumerate(sorted(langs.items(), key=lambda x: -x[1])[:5]):
        y, pct = 52 + i * 42, size / total
        b += text(620, y, name, 21) + text(1160, y, f"{pct:.1%}", 20, "#c5caed", 'text-anchor="end"')
        b += f'<rect x="780" y="{y-13}" width="290" height="8" rx="4" fill="#292e53"/>'
        b += f'<rect x="780" y="{y-13}" width="{290*pct:.1f}" height="8" rx="4" fill="{colors[i]}"/>'
    if mobile:
        width, height = 620, 520
        body = (f'<g transform="translate(30 0)">{summary}</g>'
                '<path d="M35 260H585" stroke="#393966"/>'
                f'<g transform="translate(-580 260)">{b}</g>')
    else:
        width, height = 1200, 260
        body = summary + '<path d="M570 30V230" stroke="#393966"/>' + b
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="16" '
            f'fill="#10152f" stroke="#393966"/>{body}</svg>')

if __name__ == "__main__":
    user = fetch()
    for name, mobile in [("activity", False), ("activity-mobile", True)]:
        with open(f"assets/{name}.svg", "w", encoding="utf-8") as output:
            output.write(render(user, mobile))
