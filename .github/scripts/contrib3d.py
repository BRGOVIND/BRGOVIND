#!/usr/bin/env python3
"""Builds an animated isometric 3D contribution graph (black / white / red) as an SVG.

Usage:
  GH_TOKEN=... USERNAME=... python3 contrib3d.py [output.svg]
  python3 contrib3d.py --demo [output.svg]     # sample data, no network
"""
import json, math, os, random, sys, urllib.request
from datetime import date, timedelta

TW, TH = 20, 10          # tile width/height (isometric diamond)
GAP = 1.6
MAXH = 96
W, H = 760, 490

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""

def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "contrib3d"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]

def demo():
    random.seed(4)
    end = date.today()
    start = end - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)   # back to Sunday
    weeks, d, total = [], start, 0
    for w in range(53):
        days = []
        for k in range(7):
            if d <= end:
                busy = 0.15 + 0.7 * (w / 52)
                c = int(random.random() < busy) * random.choice([1, 1, 2, 3, 5, 8, 14])
                total += c
                days.append({"date": d.isoformat(), "contributionCount": c, "weekday": k})
            d += timedelta(days=1)
        weeks.append({"contributionDays": days})
    return total, weeks

COLORS = {  # level: (top, left, right, stroke)
    0: ("#1b1b1b", "#121212", "#0b0b0b", "#2a2a2a"),
    1: ("#7d1010", "#590b0b", "#3b0707", "#9c1a1a"),
    2: ("#b81212", "#830c0c", "#5a0808", "#d62a2a"),
    3: ("#e82020", "#ad1414", "#7c0e0e", "#ff5a5a"),
    4: ("#ffffff", "#ff2a2a", "#c01212", "#ffffff"),
}

def height(c):
    return 2 if c == 0 else min(MAXH, 4 + 9 * (c ** 0.8))

def level(c, mx):
    if c == 0: return 0
    r = math.sqrt(c / mx)
    return 1 if r <= 0.35 else 2 if r <= 0.6 else 3 if r <= 0.85 else 4

def poly(pts, fill, stroke):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="0.6" stroke-linejoin="round"/>'

def build(total, weeks):
    days = [(w, dd["weekday"], dd["date"], dd["contributionCount"])
            for w, wk in enumerate(weeks) for dd in wk["contributionDays"]]
    mx = max([c for *_, c in days] + [1])
    ox, oy = 215, 165
    hw, hh = (TW - GAP) / 2, (TH - GAP / 2) / 2
    out = []
    for w, d, day, c in sorted(days, key=lambda t: (t[0] + t[1], t[0])):
        sx = ox + (w - d) * TW / 2
        sy = oy + (w + d) * TH / 2
        h = height(c)
        top, left, right, stroke = COLORS[level(c, mx)]
        yt = sy - h
        top_f = [(sx, yt - hh), (sx + hw, yt), (sx, yt + hh), (sx - hw, yt)]
        left_f = [(sx - hw, yt), (sx, yt + hh), (sx, sy + hh), (sx - hw, sy)]
        right_f = [(sx + hw, yt), (sx, yt + hh), (sx, sy + hh), (sx + hw, sy)]
        lv = level(c, mx)
        label = f"{c} contribution{'s' if c != 1 else ''} on {day}"
        delay = (w + d) * 0.012
        cls = "bar hot" if lv == 4 else "bar"
        out.append(
            f'<g class="{cls}" style="animation-delay:{delay:.2f}s">'
            f'<title>{label}</title>'
            f'{poly(left_f, left, stroke)}{poly(right_f, right, stroke)}{poly(top_f, top, stroke)}</g>')
    first = days[0][2]; last = days[-1][2]
    legend = "".join(
        f'<rect x="{70 + i * 16}" y="458" width="11" height="11" fill="{COLORS[i][1] if i < 4 else COLORS[i][1]}" stroke="{COLORS[i][3]}" stroke-width="0.6"/>'
        for i in range(5))
    css = """
.bar{transform-box:fill-box;transform-origin:50% 100%;animation:rise .7s cubic-bezier(.2,.8,.2,1) both}
.bar:hover polygon{filter:brightness(1.7)}
.hot{animation:rise .7s cubic-bezier(.2,.8,.2,1) both,glow 2.4s ease-in-out 1s infinite}
@keyframes rise{from{transform:scaleY(0);opacity:0}to{transform:scaleY(1);opacity:1}}
@keyframes glow{0%,100%{filter:drop-shadow(0 0 0 #ff2a2a)}50%{filter:drop-shadow(0 0 7px #ff2a2a)}}
@keyframes sweep{from{transform:translateX(-120px)}to{transform:translateX(900px)}}
text{font-family:Consolas,'Courier New',monospace}
"""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<style>{css}</style>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#140202"/></linearGradient>
<pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#fff" stroke-opacity="0.035"/></pattern>
<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="#ff2a2a" stop-opacity="0"/><stop offset="0.5" stop-color="#ff2a2a" stop-opacity="0.16"/><stop offset="1" stop-color="#ff2a2a" stop-opacity="0"/></linearGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="10"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
<rect width="{W}" height="{H}" fill="url(#grid)"/>
<rect y="0" width="120" height="{H}" fill="url(#beam)" style="animation:sweep 6s linear infinite"/>
{"".join(out)}
</g>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="10" fill="none" stroke="#ff2a2a" stroke-opacity="0.55"/>
<text x="26" y="40" font-size="13" fill="#ff2a2a" letter-spacing="4">// CONTRIBUTIONS</text>
<text x="26" y="82" font-size="42" font-weight="bold" fill="#ffffff">{total:,}</text>
<text x="26" y="102" font-size="12" fill="#9a9a9a">{first}  &#8594;  {last}</text>
<text x="26" y="468" font-size="11" fill="#9a9a9a">LESS</text>
{legend}
<text x="156" y="468" font-size="11" fill="#9a9a9a">MORE</text>
</svg>'''

def main():
    args = [a for a in sys.argv[1:]]
    use_demo = "--demo" in args
    args = [a for a in args if a != "--demo"]
    out = args[0] if args else "assets/contrib-3d.svg"
    if use_demo:
        total, weeks = demo()
    else:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        login = os.environ.get("USERNAME")
        if not token or not login:
            raise SystemExit("Set GH_TOKEN and USERNAME (or use --demo).")
        total, weeks = fetch(login, token)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(total, weeks))
    print(f"wrote {out} ({total} contributions)")

if __name__ == "__main__":
    main()
