"""Draws assets/year.svg: the last 12 months of contributions as one ribbon.

Each step along the ribbon is a week. Quiet weeks are a thin cord; busy weeks open it up.
Real numbers from the GitHub API, standard library only. Run daily by .github/workflows/year.yml.

Usage: GITHUB_TOKEN=... python scripts/year.py <github-user> <output.svg>
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

W, H, MID, LEFT, RIGHT, STRANDS = 1280, 300, 138, 40, 1240, 16
QUERY = 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'


def fetch(user, token):
    req = urllib.request.Request('https://api.github.com/graphql', data=json.dumps({'query': QUERY, 'variables': {'u': user}}).encode(),
                                 headers={'Authorization': f'bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'year-ribbon'})
    data = json.load(urllib.request.urlopen(req, timeout=60))
    if data.get('errors') or not data['data']['user']:
        raise SystemExit(f"GitHub API error: {data.get('errors')}")
    cal = data['data']['user']['contributionsCollection']['contributionCalendar']
    weeks = [(w['contributionDays'][0]['date'], sum(d['contributionCount'] for d in w['contributionDays'])) for w in cal['weeks']]
    return cal['totalContributions'], weeks


def curve(p):
    d = f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(len(p) - 1):
        a, b, c, e = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
        d += f'C{b[0] + (c[0] - a[0]) / 6:.1f} {b[1] + (c[1] - a[1]) / 6:.1f} {c[0] - (e[0] - b[0]) / 6:.1f} {c[1] - (e[1] - b[1]) / 6:.1f} {c[0]:.1f} {c[1]:.1f}'
    return d


def render(total, weeks):
    n = len(weeks)
    step = (RIGHT - LEFT) / (n - 1)
    top = max(8, max(c for _, c in weeks))
    raw = [math.sqrt(c / top) for _, c in weeks]
    soft = [.25 * raw[max(i - 1, 0)] + .5 * raw[i] + .25 * raw[min(i + 1, n - 1)] for i in range(n)]
    width = [13 + 80 * v for v in soft]
    mid = [MID + 16 * math.sin(i / n * math.tau * 1.5 + .6) for i in range(n)]
    lines = ''
    for s in range(STRANDS):
        t = s / (STRANDS - 1) * 2 - 1
        lines += (f'<path class="s" style="animation-delay:{-s * .3:.1f}s" stroke-opacity="{.4 + .5 * t * t:.2f}" '
                  f'd="{curve([(LEFT + i * step, mid[i] + width[i] * t) for i in range(n)])}"/>')
    ticks, last = '', None
    for i, (date, _) in enumerate(weeks):
        day = dt.date.fromisoformat(date)
        if day.month != last and last is not None and i < n - 1:
            ticks += f'<text x="{LEFT + i * step:.0f}" y="{H - 22}" text-anchor="middle">{day:%b}</text>'
        last = day.month
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{total} contributions in the last 12 months, drawn as a ribbon that opens up in busy weeks.">
<defs><linearGradient id="a" gradientUnits="userSpaceOnUse" x1="0" x2="{W}" y1="0" y2="0"><stop offset="0" stop-color="#b96a33" stop-opacity=".35"/><stop offset=".55" stop-color="#ffb067"/><stop offset="1" stop-color="#fff0da"/></linearGradient>
<radialGradient id="g" cx="1" cy=".45" r=".9"><stop offset="0" stop-color="#6d2a0b" stop-opacity=".6"/><stop offset="1" stop-color="#080709" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs>
<style>.s{{fill:none;stroke:url(#a);stroke-width:1.15;animation:f 11s ease-in-out infinite alternate}}
text{{font:17px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:#b9afa0}}
@keyframes f{{from{{transform:translateY(-4px)}}to{{transform:translateY(4px)}}}}
@media (prefers-reduced-motion:reduce){{.s{{animation:none}}}}</style>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#080709"/><rect width="{W}" height="{H}" fill="url(#g)"/>{lines}
<circle cx="{RIGHT}" cy="{mid[-1]:.0f}" r="5" fill="#70e1f5"/>{ticks}</g></svg>'''


if __name__ == '__main__':
    token = os.environ.get('GITHUB_TOKEN') or sys.exit('Set GITHUB_TOKEN')
    total, weeks = fetch(sys.argv[1], token)
    with open(sys.argv[2], 'w', encoding='utf-8', newline='\n') as f:
        f.write(render(total, weeks))
    print(f'{total} contributions, {len(weeks)} weeks -> {sys.argv[2]}')
