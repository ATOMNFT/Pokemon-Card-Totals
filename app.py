import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote, urlsplit

CACHE = Path(os.environ.get('DATA_DIR', '/data')) / 'totals.json'
LOCK = threading.Lock()
STATIC = Path(__file__).parent / 'static' / 'index.html'
VERSION = (Path(__file__).parent / 'VERSION').read_text().strip()

def now():
    return datetime.now(timezone.utc).isoformat()

def read_cache():
    try:
        data = json.loads(CACHE.read_text())
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {'languages': {}}

def count_cards(language):
    # No pagination parameters: TCGdex returns the full list.
    req = Request(f'https://api.tcgdex.net/v2/{language}/cards', headers={'User-Agent': f'PokemonCardTotals/{VERSION}', 'Accept': 'application/json'})
    with urlopen(req, timeout=45) as response:
        cards = json.load(response)
    if not isinstance(cards, list) or not cards:
        raise ValueError('Source returned an empty or invalid card list')
    ids = set()
    for card in cards:
        if not isinstance(card, dict) or not isinstance(card.get('id'), str) or not card['id']:
            raise ValueError('Source returned an invalid card record')
        ids.add(card['id'])
    return len(ids)

def fetch_set_json(language, path):
    req = Request(f'https://api.tcgdex.net/v2/{language}/{path}', headers={'User-Agent': f'PokemonCardTotals/{VERSION}', 'Accept': 'application/json'})
    with urlopen(req, timeout=15) as response:
        return json.load(response)

def newest_set(language):
    # Sort on the source's release date, then validate detailed records locally.
    sets = fetch_set_json(language, 'sets?sort:field=releaseDate&sort:order=DESC')
    if not isinstance(sets, list) or not sets:
        raise ValueError('Invalid set list')
    today = datetime.now(timezone.utc).date()
    for brief in sets:
        if not isinstance(brief, dict) or not isinstance(brief.get('id'), str):
            continue
        detail = fetch_set_json(language, 'sets/' + quote(brief['id'], safe=''))
        if not isinstance(detail, dict):
            raise ValueError('Invalid set detail')
        try:
            released = date.fromisoformat(detail.get('releaseDate', ''))
        except (ValueError, TypeError):
            continue
        if released > today or detail.get('serie', {}).get('id') == 'tcgp':
            continue
        name = detail.get('name')
        if not isinstance(name, str) or not name.strip():
            continue
        abbreviation = detail.get('abbreviation', {})
        official = abbreviation.get('official') if isinstance(abbreviation, dict) else None
        code = official if isinstance(official, str) and official.strip() else brief['id']
        return {'id': brief['id'], 'code': code.strip(), 'name': name, 'release_date': released.isoformat(), 'code_source': 'official' if code == official else 'set_id'}
    raise ValueError('No released set found')

def refresh():
    with LOCK:
        data = read_cache()
        data['last_attempt'] = now()
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {lang: pool.submit(count_cards, lang) for lang in ('en', 'ja')}
            set_futures = {lang: pool.submit(newest_set, lang) for lang in ('en', 'ja')}
            for lang, future in futures.items():
                item = data['languages'].setdefault(lang, {})
                try:
                    total = future.result()
                    previous = item.get('total')
                    item.update(total=total, delta=total-previous if isinstance(previous, int) else None, updated_at=now(), error=None)
                except Exception:
                    item['error'] = 'Could not reach or validate TCGdex. Try refreshing again.'
                try:
                    item.update(latest_set=set_futures[lang].result(), set_updated_at=now(), set_error=None)
                except Exception:
                    item['set_error'] = 'Newest set could not be updated.'
        try:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            temporary = CACHE.with_suffix('.tmp')
            temporary.write_text(json.dumps(data))
            temporary.replace(CACHE)
        except OSError:
            data['warning'] = 'Could not save totals. Check the data volume permissions.'
        return data

class Handler(BaseHTTPRequestHandler):
    def send(self, status, content, kind):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if urlsplit(self.path).path == '/':
            self.send(200, STATIC.read_text().replace('__APP_VERSION__', VERSION).encode(), 'text/html; charset=utf-8')
        elif self.path == '/api/totals':
            with LOCK:
                data = read_cache()
            self.send(200, json.dumps(data).encode(), 'application/json')
        elif self.path == '/health':
            self.send(200, b'ok', 'text/plain')
        else:
            self.send(404, b'Not found', 'text/plain')

    def do_POST(self):
        if self.path != '/api/refresh':
            self.send(404, b'Not found', 'text/plain')
            return
        # Browser cross-origin fetches cannot invoke a refresh without preflight.
        if self.headers.get('X-Widget-Refresh') != '1':
            self.send(400, b'Missing refresh header', 'text/plain')
            return
        self.send(200, json.dumps(refresh()).encode(), 'application/json')

if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', '8080'))), Handler).serve_forever()
