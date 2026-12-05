"""Render the contribution card (assets/activity-dark.svg, assets/activity-light.svg) from live GitHub data.
Needs GITHUB_TOKEN in the environment. Run: python scripts/activity.py"""
import base64, datetime, json, os, urllib.request
from html import escape

USER = "Swathilekha"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "scripts", "fonts")

QUERY = """query($login:String!){user(login:$login){
  repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["data"]["user"]

THEMES = {
    "dark":  dict(bg="#0d1117", card="#161b22", border="#30363d", fg="#e6edf3", mute="#7d8590", accent="#2f81f7",
                  levels=["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]),
    "light": dict(bg="#ffffff", card="#f6f8fa", border="#d0d7de", fg="#1f2328", mute="#656d76", accent="#0969da",
                  levels=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]),
}

def font_css():
    b = lambda f: base64.b64encode(open(os.path.join(FONT_DIR, f), "rb").read()).decode()
    return (f"@font-face{{font-family:'AR';src:url(data:font/woff2;base64,{b('Archivo-400.woff2')}) format('woff2');font-weight:100 900}}"
            f"@font-face{{font-family:'JB';src:url(data:font/woff2;base64,{b('JetBrainsMono-500.woff2')}) format('woff2');font-weight:100 800}}")

def level(c, q):
    if c == 0: return 0
    return 1 if c <= q[0] else 2 if c <= q[1] else 3 if c <= q[2] else 4

def render(data, t, css):
    cal = data["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    counts = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    q = [counts[int(len(counts) * p)] for p in (.25, .5, .75)] if counts else [1, 2, 3]
    active = sum(1 for d in days if d["contributionCount"])
    best = cur = 0
    for d in days:
        cur = cur + 1 if d["contributionCount"] else 0
        best = max(best, cur)
    sans = "AR,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
    mono = "JB,ui-monospace,Menlo,monospace"
    W, H = 1000, 300
    p = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>',
         f'<text x="40" y="44" font-family="{mono}" font-size="12" font-weight="600" letter-spacing="1.5" fill="{t["accent"]}">CONTRIBUTIONS</text>']
    stats = [(f'{cal["totalContributions"]:,}', "in the last year"), (str(active), "active days"),
             (f"{best} days", "longest streak"), (str(data["repositories"]["totalCount"]), "public repos")]
    for i, (v, l) in enumerate(stats):
        x = 40 + i * 232
        p.append(f'<rect x="{x}" y="62" width="216" height="62" rx="10" fill="{t["card"]}" stroke="{t["border"]}"/>')
        p.append(f'<text x="{x+16}" y="94" font-family="{sans}" font-size="22" font-weight="800" fill="{t["fg"]}">{escape(v)}</text>')
        p.append(f'<text x="{x+16}" y="113" font-family="{sans}" font-size="12.5" fill="{t["mute"]}">{escape(l)}</text>')
    cell, gap, ox, oy = 13, 3.5, 72, 160
    months, last = [], None
    for wi, w in enumerate(weeks):
        m = datetime.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        if m != last and wi < len(weeks) - 2:
            months.append((wi, m)); last = m
        for d in w["contributionDays"]:
            di = datetime.date.fromisoformat(d["date"]).isoweekday() % 7
            fill = t["levels"][level(d["contributionCount"], q)]
            p.append(f'<rect x="{ox+wi*(cell+gap):.1f}" y="{oy+di*(cell+gap):.1f}" width="{cell}" height="{cell}" rx="2.5" fill="{fill}">'
                     f'<title>{d["contributionCount"]} on {d["date"]}</title></rect>')
    months = [mw for i, mw in enumerate(months) if i + 1 >= len(months) or months[i+1][0] - mw[0] >= 3]
    for wi, m in months:
        p.append(f'<text x="{ox+wi*(cell+gap):.1f}" y="{oy-8}" font-family="{sans}" font-size="11" fill="{t["mute"]}">{m}</text>')
    for di, lbl in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        p.append(f'<text x="40" y="{oy+di*(cell+gap)+10:.1f}" font-family="{sans}" font-size="11" fill="{t["mute"]}">{lbl}</text>')
    ly = oy + 7 * (cell + gap) + 10
    p.append(f'<text x="40" y="{ly+10}" font-family="{mono}" font-size="11" fill="{t["mute"]}">updated {datetime.date.today():%d %b %Y} from the GitHub API</text>')
    lx = W - 40 - 5 * 17 - 34
    p.append(f'<text x="{lx-34}" y="{ly+10}" font-family="{sans}" font-size="11" fill="{t["mute"]}">Less</text>')
    for i, c in enumerate(t["levels"]):
        p.append(f'<rect x="{lx+i*17}" y="{ly}" width="12" height="12" rx="2.5" fill="{c}"/>')
    p.append(f'<text x="{lx+5*17+4}" y="{ly+10}" font-family="{sans}" font-size="11" fill="{t["mute"]}">More</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs><style>{css}</style></defs>{"".join(p)}</svg>')

if __name__ == "__main__":
    data, css = fetch(), font_css()
    for mode, t in THEMES.items():
        with open(os.path.join(ROOT, "assets", f"activity-{mode}.svg"), "w") as f:
            f.write(render(data, t, css))
    print("total", data["contributionsCollection"]["contributionCalendar"]["totalContributions"])
