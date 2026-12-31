from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.labels = {}
        self.target = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('data-date') and a.get('data-level'):
            self.days[a['id']] = {'date': a['data-date'], 'level': int(a['data-level'])}
        if tag == 'tool-tip' and a.get('for'):
            self.target = a['for']
            self.labels[self.target] = ''

    def handle_data(self, value):
        if self.target:
            self.labels[self.target] += value

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.target = None


def collect(html):
    parser = Calendar()
    parser.feed(html)
    result = []
    for key, day in parser.days.items():
        label = parser.labels.get(key, '').strip()
        match = re.match(r'([\d,]+) contributions?\b', label)
        if match:
            count = int(match[1].replace(',', ''))
        elif label.startswith('No contributions'):
            count = 0
        else:
            raise ValueError(f'Unrecognized public contribution label for {day["date"]}')
        result.append({**day, 'count': count})
    result.sort(key=lambda d: d['date'])
    if not 350 <= len(result) <= 380:
        raise ValueError('Incomplete public contribution calendar')
    active = sum(d['count'] > 0 for d in result)
    streak = longest = 0
    for day in result:
        streak = streak + 1 if day['count'] else 0
        longest = max(streak, longest)
    return {'username': 'chencio', 'source': 'https://github.com/users/chencio/contributions',
            'from': result[0]['date'], 'to': result[-1]['date'],
            'total': sum(d['count'] for d in result), 'activeDays': active,
            'longestStreak': longest, 'last30': sum(d['count'] for d in result[-30:]),
            'days': result}


def svg_card(data):
    colors = ['#e7e8db', '#bacd94', '#8da967', '#5c8152', '#2c513a']
    cells = []
    for index, day in enumerate(data['days']):
        x, y = 44 + index // 7 * 14, 157 + index % 7 * 14
        cells.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{colors[day["level"]]}"><title>{day["date"]}: {day["count"]} contributions</title></rect>')
    stats = [('CONTRIBUTIONS', data['total']), ('ACTIVE DAYS', data['activeDays']),
             ('BEST STREAK', data['longestStreak']), ('LAST 30 DAYS', data['last30'])]
    labels = ''.join(f'<text x="{44+i*194}" y="86" font-size="10" fill="#77836e">{name}</text><text x="{44+i*194}" y="121" font-size="29" font-weight="700">{count}</text>' for i, (name, count) in enumerate(stats))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 290" role="img" aria-label="chencio public GitHub contributions">
<rect x="1" y="1" width="838" height="288" rx="24" fill="#f2f2e9" stroke="#c4cbb8"/>
<g font-family="monospace" fill="#2c513a"><text x="44" y="42" font-size="15" font-weight="700">CHENCIO / CONTRIBUTIONS</text><text x="796" y="41" text-anchor="end" font-size="10" fill="#77836e">{escape(data['from'])} — {escape(data['to'])}</text>{labels}{''.join(cells)}<text x="44" y="270" font-size="9" fill="#77836e">PUBLIC PROFILE DATA · UPDATED DAILY</text></g></svg>'''


def svg_game():
    return '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 300" role="img" aria-label="Play Contribution Quest">
<style>@keyframes hop{0%,100%{transform:translateY(0)}50%{transform:translateY(-44px)}}@keyframes blink{50%{opacity:.3}}.hero{animation:hop 1.3s ease-in-out infinite}.coin{animation:blink 1.3s infinite}@media(prefers-reduced-motion:reduce){.hero,.coin{animation:none}}</style>
<rect x="7" y="10" width="826" height="280" rx="28" fill="#c8cfbf"/><rect x="1" y="1" width="826" height="280" rx="28" fill="#dedfd3" stroke="#b9bfae"/>
<rect x="28" y="24" width="770" height="213" rx="16" fill="#535e57"/><rect x="49" y="43" width="728" height="171" fill="#d4dfad"/>
<g fill="#293e30" font-family="monospace"><text x="68" y="69" font-size="13">WORLD 01 / CONTRIBUTION QUEST</text><text x="755" y="68" font-size="10" text-anchor="end">POCKET / DEV</text>
<text x="412" y="113" font-size="23" text-anchor="middle" font-weight="bold">PRESS START</text><text x="412" y="139" font-size="11" text-anchor="middle">CLICK TO PLAY · KEYBOARD + TOUCH</text>
<rect x="49" y="199" width="728" height="15"/><g fill="#617d49"><rect x="190" y="178" width="26" height="21"/><rect x="276" y="161" width="25" height="38"/><rect x="540" y="174" width="28" height="25"/><rect x="644" y="156" width="25" height="43"/></g>
<g class="coin" fill="#617d49"><ellipse cx="205" cy="148" rx="5" ry="8"/><ellipse cx="555" cy="146" rx="5" ry="8"/><ellipse cx="658" cy="128" rx="5" ry="8"/></g>
<g class="hero"><path d="M130 173h12v5h4v7h-5v10h-6v-5h-5v5h-5v-13h5z"/></g>
<text x="49" y="259" font-size="13" fill="#475e50">POCKET / DEV</text><text x="410" y="258" text-anchor="middle" font-size="10" fill="#6e7d65">A SMALL ADVENTURE, ONE STEP AT A TIME.</text><circle cx="728" cy="255" r="10" fill="#a37580"/><circle cx="761" cy="249" r="10" fill="#a37580"/></g></svg>'''


def main():
    import sys
    if len(sys.argv) > 1:
        html = Path(sys.argv[1]).read_text()
    else:
        request = urllib.request.Request('https://github.com/users/chencio/contributions', headers={'User-Agent': 'chencio-profile-contributions', 'Accept-Language': 'en-US'})
        with urllib.request.urlopen(request, timeout=30) as response:
            html = response.read().decode('utf-8')
    data = collect(html)
    assets = ROOT / 'assets'
    assets.mkdir(exist_ok=True)
    (assets / 'contributions.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    (assets / 'contributions.svg').write_text(svg_card(data))
    (assets / 'play.svg').write_text(svg_game())
    print(f'Public calendar: {data["total"]} contributions, {data["from"]} to {data["to"]}')


if __name__ == '__main__':
    main()
