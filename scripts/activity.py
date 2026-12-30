"""Builds responsive activity charts from real GitHub data."""
import json, os, urllib.request
from html import escape

QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{totalContributions}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{
  languages(first:100,orderBy:{field:SIZE,direction:DESC}){totalSize edges{size node{name}}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": "eb30u"}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req) as r:
        out = json.load(r)
    if "errors" in out:
        raise SystemExit(out["errors"])
    return out["data"]["user"]

def render(user, mobile=False, full=False):
    c = user["contributionsCollection"]
    repos = user["repositories"]
    stats = [("Contributions", c["contributionCalendar"]["totalContributions"]),
             ("Commits", c["totalCommitContributions"]),
             ("Pull requests", c["totalPullRequestContributions"]),
             ("Repositories", repos["totalCount"])]
    sizes = {}
    total = 0
    for repo in repos["nodes"]:
        languages = repo["languages"]
        total += languages["totalSize"]
        for edge in languages["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
    top = sorted(sizes.items(), key=lambda item: -item[1])
    if not full:
        top = top[:16]
    cols = 2 if mobile else 4
    width = cols * 292
    rows = (len(top) + cols - 1) // cols
    divider = 0 if full else (65 if mobile else 54)
    height = divider + 43 + rows * 43
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="Segoe UI,Arial,sans-serif" fill="#fff">',
           '<style>@media(prefers-reduced-motion:no-preference){.arc{animation:fill 1s ease-out backwards}'
           '@keyframes fill{from{stroke-dasharray:0 100}}}</style>',
           f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="13" fill="#000"/>']

    def text(x, y, label, size, color="#fff", attrs=""):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {attrs}>{escape(str(label))}</text>')

    for i, (label, value) in enumerate([] if full else stats):
        x = (i + .5) * width / 4
        if not mobile:
            text(x-40, 37, f"{value:,}", 27, attrs='text-anchor="end" font-weight="600"')
            text(x-30, 36, label, 20, "#ccc")
            continue
        text(x, 32, f"{value:,}", 29, attrs='text-anchor="middle" font-weight="600"')
        text(x, 55, label, 17, "#bcbcbc", 'text-anchor="middle"')
    svg.append(f'<path d="M0 {divider}H{width}" stroke="#333"/>')
    text(22, divider+24, f"{len(sizes)} LANGUAGES" if full else f"TOP {len(top)} OF {len(sizes)} LANGUAGES", 15, "#ddd", 'letter-spacing="2" font-weight="600"')
    text(width-22, divider+24, "BY CODE SIZE", 14, "#aaa", 'letter-spacing="2" text-anchor="end"')
    for i, (name, count) in enumerate(top):
        col, row = divmod(i, rows)
        x, y = col * 292, divider + 54 + 43 * row
        pct = 100 * count / max(1, total)
        if row:
            svg.append(f'<path d="M{x+20} {y-21}h252" stroke="#262626"/>')
        svg.append(f'<g transform="translate({x+34} {y}) rotate(-90)" fill="none" stroke-width="3.8">'
                   '<circle r="12" stroke="#393939"/>'
                   f'<circle class="arc" r="12" pathLength="100" stroke="#fff" stroke-dasharray="{pct:.5f} 100" '
                   f'style="animation-delay:{(i % 16)*45}ms"/></g>')
        text(x+60, y+6, name, min(20, 212/len(name)))
        text(x+270, y+6, f"{pct:.2f}%" if pct >= .01 else "<0.01%", 17, "#ccc",
             'font-family="Consolas,monospace" text-anchor="end"')
    return "\n".join(svg + ["</svg>"])


if __name__ == "__main__":
    user = fetch()
    for name, full in [("activity", False), ("languages", True)]:
        for suffix, mobile in [("", False), ("-mobile", True)]:
            svg = render(user, mobile, full)
            with open(f"assets/{name}{suffix}.svg", "w", encoding="utf-8") as output:
                output.write(svg)
