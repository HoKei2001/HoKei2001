#!/usr/bin/env python3
"""Render an accurate GitHub contribution calendar using only the standard library."""
import argparse
from datetime import date
from html import escape
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
QUERY = '''query { user(login:"HoKei2001") { contributionsCollection {
  contributionCalendar { weeks { contributionDays {
    date contributionCount contributionLevel weekday
  } } }
} } }'''
LEVELS = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']
FISH = 'M0 2h2v3h2V2h2v8H4V7H2v3H0z M7 1h6v1h2v2h1v4h-1v2h-2v1H7V9H6V3h1z M12 10h2v2h-2z'


def fetch():
    token = os.environ.get('GH_TOKEN')
    if not token:
        raise ValueError('GH_TOKEN is required; use the built-in GitHub Actions token.')
    request = Request('https://api.github.com/graphql',
                      data=json.dumps({'query': QUERY}).encode(),
                      headers={'Authorization': f'Bearer {token}',
                               'Content-Type': 'application/json', 'User-Agent': 'HQ-Lab-calendar'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** (attempt + 1))


def validate(payload):
    if payload.get('errors'):
        raise ValueError('GitHub returned GraphQL errors; keeping the previous images.')
    weeks = payload['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    if not 52 <= len(weeks) <= 54:
        raise ValueError('Unexpected calendar length')
    days = [day for week in weeks for day in week['contributionDays']]
    # GitHub pads the first week back to Sunday.
    if not 365 <= len(days) <= 372:
        raise ValueError('Expected a complete rolling year')
    previous = None
    for day in days:
        current = date.fromisoformat(day['date'])
        if previous is not None and (current - previous).days != 1:
            raise ValueError('Missing or duplicate calendar date')
        if (current.weekday() + 1) % 7 != day['weekday']:
            raise ValueError('Invalid weekday')
        if type(day['contributionCount']) is not int or day['contributionCount'] < 0:
            raise ValueError('Invalid daily count')
        if day['contributionLevel'] not in LEVELS:
            raise ValueError('Unknown contribution level')
        previous = current
    return weeks, days


def render(weeks, days, dark):
    bg, fg, muted, mint = ('#111614', '#f2f6f3', '#9aa9a1', '#98f5c3') if dark else ('#f3f6f2', '#17251d', '#586b5e', '#207c50')
    colors = ['#26322b', '#24543a', '#347b50', '#63b782', '#98f5c3'] if dark else ['#e0e8df', '#bbdfc5', '#7bb692', '#41815e', '#205c3c']
    start, end = days[0]['date'], days[-1]['date']
    total = sum(day['contributionCount'] for day in days)
    s = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="310" viewBox="0 0 1200 310" role="img" aria-labelledby="title desc">
<title id="title">Qi He's GitHub contributions: {start} to {end}</title>
<desc id="desc">{total} contributions in the displayed period. Every square represents a day; darker or brighter green means more activity. The decorative HQ fish swims above the calendar.</desc>
<style>@keyframes swim {{0%,100% {{transform:translateX(0)}} 50% {{transform:translateX(920px)}}}} .swimmer {{animation:swim 32s ease-in-out infinite}} @media (prefers-reduced-motion:reduce) {{.swimmer {{animation:none}}}}</style>
<rect width="1200" height="310" rx="12" fill="{bg}"/>
<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif" fill="{fg}">
<text x="48" y="42" font-size="14" font-weight="600" letter-spacing="2">THE DAILY CURRENT</text>
<text x="1152" y="42" text-anchor="end" font-family="monospace" fill="{muted}" font-size="12">{start} — {end}</text>
<path d="M48 104H1152" stroke="{colors[0]}"/>
<g transform="translate(58 65)"><g class="swimmer"><g transform="scale(2.3)" shape-rendering="crispEdges"><path d="{FISH}" fill="{mint}"/><path d="M9 3h4v5H9z" fill="{bg}"/><path d="M12 4h1v1h-1z" fill="{fg}"/></g></g></g>''']
    pitch = 1080 / len(weeks)
    last_month = None
    for col, week in enumerate(weeks):
        for day in week['contributionDays']:
            x, y = 72 + col * pitch, 137 + day['weekday'] * 17
            d = date.fromisoformat(day['date'])
            if d.month != last_month and (col == 0 or d.day == 1):
                # Avoid colliding month labels at the trailing partial week.
                if col < len(weeks) - 2:
                    s.append(f'<text x="{x:.2f}" y="125" fill="{muted}" font-size="10">{d.strftime("%b")}</text>')
                last_month = d.month
            color = colors[LEVELS.index(day['contributionLevel'])]
            label = escape(f'{day["date"]}: {day["contributionCount"]} contributions')
            s.append(f'<rect x="{x:.2f}" y="{y}" width="13" height="13" rx="2" fill="{color}"><title>{label}</title></rect>')
    for row, label in [(1, 'M'), (3, 'W'), (5, 'F')]:
        s.append(f'<text x="48" y="{147 + row * 17}" fill="{muted}" font-size="10">{label}</text>')
    s.append(f'<text x="48" y="281" fill="{muted}" font-size="12">{total:,} contributions · A little progress, day by day.</text>')
    s.append(f'<text x="978" y="281" fill="{muted}" font-size="10">Less</text>')
    for i, color in enumerate(colors):
        s.append(f'<rect x="{1008+i*19}" y="271" width="13" height="13" rx="2" fill="{color}"/>')
    s.append(f'<text x="1110" y="281" fill="{muted}" font-size="10">More</text></g></svg>\n')
    return '\n'.join(s)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, help='Use an existing GraphQL JSON response for local validation')
    args = parser.parse_args()
    payload = json.loads(args.data.read_text()) if args.data else fetch()
    weeks, days = validate(payload)
    # Render and validate both before replacing either existing image.
    import xml.etree.ElementTree as ET
    outputs = {theme: render(weeks, days, theme == 'dark') for theme in ('light', 'dark')}
    for svg in outputs.values():
        ET.fromstring(svg)
    for theme, svg in outputs.items():
        target = ROOT / 'assets' / f'contributions-{theme}.svg'
        temporary = target.with_suffix('.tmp')
        temporary.write_text(svg)
        temporary.replace(target)
    print(f'Rendered {len(days)} days ({days[0]["date"]} to {days[-1]["date"]})')


if __name__ == '__main__':
    main()
