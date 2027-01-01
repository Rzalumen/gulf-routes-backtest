#!/usr/bin/env python3
"""ACARS archive (Airframes Pro) — the owner 28 Oct 2026: "save records, don't toss data out".
30 Oct 2026: worldwide for the bot's own aircraft (US, UK, Israel, Russia, China military + government), started by the bot.

Every run:
  1. Hex list = HEXES env (the bot's in-scope aircraft from its own worldwide feed, sent with repository_dispatch)
               or, on the backup cron, US/UK/IL/RU/CN military airborne now (adsb.lol /v2/mil)
               + every hex already in acars/known.json seen in the last KEEP_DAYS days
               + (backfill) the same countries' hexes in history-2025 legs.csv from the last 30 days.
  2. For each hex: Airframes /v1/messages?icao=HEX&timeframe=… paged by offset (100 per page).
  3. New messages (by id) are appended to acars/msgs/YYYY-MM-DD.jsonl (by message time). Never rewritten, never deleted.
     Days older than yesterday are gzipped to YYYY-MM-DD.jsonl.gz (same bytes, checked before the plain file goes; 4 Nov 2026).
  4. Messages that state a destination are appended to acars/destinations.csv.
  5. acars/latest.json = last 24 h digest the bot reads (one file, one Google fetch): per hex newest messages + stated destination,
     plus the newest 60 messages overall for the dashboard ACARS card.
Usage: AIRFRAMES_KEY=… archive.py <data dir> [--backfill]   |   archive.py --selftest
"""
import csv, datetime, glob, gzip, json, os, re, subprocess, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

API = 'https://api.airframes.io/v1/messages'
STATS = {'http': {}, 'hexes': 0, 'from_bot': 0}   # written into latest.json so the bot side can see why a run found nothing
KEEP_DAYS = 3
# libacars decode_acars_apps (MIT, github.com/szpajder/libacars v2.2.1), built by the workflow: turns the binary FANS-1/A
# CPDLC / ADS-C payloads (#MD/AA … .AT1. etc.) into readable text. Unset or missing = no decoding, archive runs as before.
LA = os.environ.get('LIBACARS_DECODE', '')
INI = re.compile(r'INI/ID\w+,[A-Z]+\d{1,4},\w{8,13}/.*?/AF[A-Z]{4},[A-Z]{4}/TD\d{6}')
LA_NEED = re.compile(r'\.(AT1|CR1|CC1|DR1|ADS)\.')

# ICAO address blocks (only used on military-flagged lists, so airliners of these countries never enter)
BLOCKS = {'US': (0xADF7C8, 0xAFFFFF), 'UK': (0x43C000, 0x43CFFF), 'IL': (0x738000, 0x73FFFF),
          'RU': (0x100000, 0x1FFFFF), 'CN': (0x780000, 0x7BFFFF)}

def country(h):
    try: n = int(str(h).lstrip('~'), 16)
    except ValueError: return ''
    for c, (a, b) in BLOCKS.items():
        if a <= n <= b: return c
    return ''

def mil(h):
    return country(h) in ('US', 'UK')   # backfill from legs.csv keeps its 28 Oct scope

def parse(tx):
    """Destination ONLY when the message states it (same rules as acarsParse_ in aircraft.gs)."""
    tx = tx or ''
    m = re.search(r'DA:([A-Z]{4}):AA:([A-Z]{4})', tx)
    if m: return {'k': 'flight plan', 'from': m[1], 'to': m[2]}
    m = re.search(r'/AF([A-Z]{4}),([A-Z]{4})', tx)
    if m: return {'k': 'route', 'from': m[1], 'to': m[2]}
    # this field is the NEXT waypoint: PPOS (present position) and INTC (intercept point) are flight-computer words, not airfields
    m = re.search(r'/PSN[0-9NSEW]+,\d+,\d+,(?!PPOS|INTC)([A-Z]{4}),(\d{6})', tx)
    if m: return {'k': 'position report', 'to': m[1], 'eta': m[2]}
    m = re.search(r'\b([A-Z]{4}) ARR ATIS', tx)
    if m: return {'k': 'arrival ATIS request', 'to': m[1]}
    return None

def callsign(tx):
    m = re.search(r'/ID\w+,([A-Z]{2,6}\d{1,4})\b', tx or '')
    return m[1] if m else ''

def decode(m):
    """Readable libacars text for CPDLC / ADS-C / media-advisory messages ('' when not needed or not possible)."""
    tx, lab = m.get('text') or '', m.get('label') or ''
    if not LA or not os.path.exists(LA) or len(lab) != 2 or not (LA_NEED.search(tx) or lab == 'SA'): return ''
    dirs = {'uplink': ['u'], 'downlink': ['d']}.get(m.get('linkDirection'), ['d', 'u'])
    for dr in dirs:
        try: out = subprocess.run([LA, dr, lab, tx], capture_output=True, text=True, timeout=10).stdout
        except Exception: return ''
        out = (out[len(tx):] if out.startswith(tx) else out).strip()   # the tool echoes the message first
        if out and not re.search(r'unparseable|error|unknown', out, re.I):
            STATS['decoded'] = STATS.get('decoded', 0) + 1; return out[:1500]
    return ''

def get(url, headers=None, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=dict({'User-Agent': 'gulf-alerts-acars/1.0 (Airframes Pro API client)'}, **(headers or {}))), timeout=60) as r:
                STATS['http']['200'] = STATS['http'].get('200', 0) + 1
                return json.load(r)
        except urllib.error.HTTPError as e:
            STATS['http'][str(e.code)] = STATS['http'].get(str(e.code), 0) + 1
            if 'why' not in STATS:
                try: STATS['why'] = re.sub(r'\s+', ' ', e.read().decode('utf-8', 'replace'))[:200]
                except Exception: STATS['why'] = '?'
                STATS['key_len'] = len(os.environ.get('AIRFRAMES_KEY', '')); STATS['key_bearer'] = os.environ.get('AIRFRAMES_KEY', '').lower().startswith('bearer')
            if e.code == 429 and i < tries - 1:
                time.sleep(int(e.headers.get('Retry-After') or 15) + 1); continue
            print('HTTP', e.code, url.split('?')[0]); return None
        except Exception as e:
            STATS['http']['ERR ' + type(e).__name__] = STATS['http'].get('ERR ' + type(e).__name__, 0) + 1
            print('ERR', e); time.sleep(5)
    return None

def messages(hexid, key, timeframe, max_pages, have=frozenset()):
    """Newest first, 100 per page. Stops after a page whose messages are all already stored (`have` = ids of the last
    2 days): older pages can only hold stored messages too (4 Nov 2026 perf: a chatty C-17 re-downloaded ~1,000 a run)."""
    out = []
    for p in range(max_pages):
        j = get('%s?icao=%s&timeframe=%s&exclude_labels=_d,Q0&offset=%d' % (API, hexid, timeframe, p * 100), {'Authorization': 'Bearer ' + key})
        m = j if isinstance(j, list) else (j or {}).get('messages') or (j or {}).get('data') or []
        out += m
        if len(m) < 100 or (have and all(x.get('id') in have for x in m)): break
    return out

def day_lines(d, day):
    """Every stored line of one day: the gzipped closed part first, then any plain part (today, or late messages)."""
    p = os.path.join(d, 'msgs', day + '.jsonl')
    for q, op in ((p + '.gz', gzip.open), (p, open)):
        if os.path.exists(q):
            with op(q, 'rt') as f: yield from f

def compact(d, now):
    """Closed days (older than yesterday) → .jsonl.gz. A plain file next to an existing .gz (late messages) is added as a
    new gzip member. Nothing is lost: the .gz must read back as old + new bytes before the plain file is removed."""
    keep = {(now - datetime.timedelta(days=k)).date().isoformat() for k in range(2)}
    n = 0
    for p in sorted(glob.glob(os.path.join(d, 'msgs', '*.jsonl'))):
        if os.path.basename(p)[:10] in keep: continue
        raw = open(p, 'rb').read(); g = p + '.gz'
        old = gzip.open(g).read() if os.path.exists(g) else b''
        try:
            with gzip.open(g, 'ab', compresslevel=9) as f: f.write(raw)
            ok = gzip.open(g).read() == old + raw
        except Exception as e:
            ok = False; print('gzip error', g, e)
        if not ok:   # put the .gz back as it was, keep the plain file, never block saving new messages
            if old:
                with gzip.open(g, 'wb', compresslevel=9) as f: f.write(old)
            elif os.path.exists(g): os.remove(g)
            print('::warning::gzip check failed for', os.path.basename(p), '- plain file kept'); continue
        os.remove(p); n += 1
    print('days gzipped', n)

def main(d, backfill):
    key = os.environ['AIRFRAMES_KEY']
    now = datetime.datetime.now(datetime.timezone.utc)
    os.makedirs(os.path.join(d, 'msgs'), exist_ok=True)
    kp = os.path.join(d, 'known.json')
    known = json.load(open(kp)) if os.path.exists(kp) else {}
    hexes = {h for h, t in known.items() if now - datetime.datetime.fromisoformat(t) < datetime.timedelta(days=KEEP_DAYS)}
    sent = [h.strip().upper().lstrip('~') for h in os.environ.get('HEXES', '').split(',') if re.fullmatch(r'~?[0-9A-Fa-f]{6}', h.strip())]
    if sent:
        # aircraft the bot sees flying now: every run. Recently heard but not flying now: once every 3 h (the first run
        # after 00/03/06… UTC) — each request covers the last 24 h, so nothing is missed (4 Nov 2026 perf: ~330 of 600 hexes)
        # 1 Jan 2027: parked US aircraft are read every run too. Flight plans are sent 1-2 h BEFORE take-off; RCH248 filed
        # 11:58 UTC and reached us at 13:18, after its planned take-off. ~300 more requests a run, ~28,000 a day of Pro's 50,000.
        if not (backfill or (now.hour % 3 == 0 and now.minute < 30)):
            hexes = {h for h in hexes if country(h) == 'US'}
        hexes |= set(sent)
    else:   # backup cron: no list from the bot
        live = get('https://api.adsb.lol/v2/mil') or {}
        hexes |= {a['hex'].upper() for a in live.get('ac', []) if country(a.get('hex', ''))}
    print('from bot', len(sent))
    legs = os.environ.get('LEGS', 'legs.csv')
    if backfill and os.path.exists(legs):
        cut = (now.date() - datetime.date(1970, 1, 1)).days - 30
        hexes |= {r['hex'].upper().lstrip('~') for r in csv.DictReader(open(legs)) if int(r['day']) >= cut and mil(r['hex'].lstrip('~'))}
    print('hexes', len(hexes)); STATS['hexes'] = len(hexes); STATS['from_bot'] = len(sent)
    seen = {}   # day file -> set of ids already stored
    def ids(day):
        if day not in seen:
            seen[day] = {json.loads(l)['id'] for l in day_lines(d, day)}
        return seen[day]
    dp = os.path.join(d, 'destinations.csv')
    new_dest = not os.path.exists(dp)
    dest = open(dp, 'a', newline=''); w = csv.writer(dest)
    if new_dest: w.writerow(['msg_time', 'hex', 'tail', 'callsign', 'kind', 'from', 'to', 'eta', 'msg_id'])
    n_new = n_dest = 0
    STATS['libacars'] = bool(LA and os.path.exists(LA))   # visible in latest.json (run logs can't be read from the bot side)
    # Fetch in parallel, write in order (4 Nov 2026 review: 693 hexes one by one = ~5 min a run x ~50 runs/day ~ 9,000
    # Actions minutes/month). Writes stay single-threaded, so the day files and destinations.csv are unchanged.
    # ponytail: fixed pool of WORKERS; 429s are still handled by get() (Retry-After).
    tf, pages = ('last-month', 30) if backfill else ('last-day', 10)
    days2 = [(now - datetime.timedelta(days=k)).date().isoformat() for k in range(2)]
    have = frozenset() if backfill else frozenset(i for day in days2 for i in ids(day))   # read-only in the workers
    with ThreadPoolExecutor(int(os.environ.get('WORKERS', '16'))) as ex:   # 429s still handled by get() (Retry-After)
        got = ex.map(lambda h: (h, messages(h, key, tf, pages, have)), sorted(hexes))
    for h, ms in got:
        if ms: known[h] = now.isoformat(timespec='seconds')
        for m in ms:
            ts = str(m.get('timestamp') or m.get('createdAt') or '')
            if not ts or m.get('id') is None: continue
            day = ts[:10]
            if m['id'] in ids(day): continue
            st = m.get('station') or {}
            m['station'] = {k: st.get(k) for k in ('ident', 'sourceType', 'sourceProtocol', 'nearestAirportIcao')}
            m['_hex'] = h
            dec = decode(m)
            if dec: m['decoded'] = dec
            with open(os.path.join(d, 'msgs', day + '.jsonl'), 'a') as f: f.write(json.dumps(m, separators=(',', ':')) + '\n')
            ids(day).add(m['id']); n_new += 1
            p = parse(m.get('text'))
            if p:
                w.writerow([ts, h, (m.get('airframe') or {}).get('tail') or '', callsign(m.get('text')), p['k'], p.get('from', ''), p['to'], p.get('eta', ''), m['id']])
                n_dest += 1
    dest.close()
    json.dump(known, open(kp, 'w'), indent=0, sort_keys=True)
    latest(d, now)
    compact(d, now)
    print('new messages', n_new, 'new destinations', n_dest)

def latest(d, now):
    """acars/latest.json from the stored messages of the last 24 h (never rebuilt from the API)."""
    cut = (now - datetime.timedelta(hours=24)).isoformat()
    rows = []
    for day in {(now - datetime.timedelta(days=1)).date().isoformat(), now.date().isoformat()}:
        rows += [m for m in map(json.loads, day_lines(d, day)) if str(m.get('timestamp') or '') >= cut]
    rows.sort(key=lambda m: str(m.get('timestamp')), reverse=True)
    seen = {}   # hex → message times over the last 7 days ("heard again after N h silent", 31 Oct 2026)
    for k in range(8):
        for ln in day_lines(d, (now - datetime.timedelta(days=k)).date().isoformat()):
            try: m7 = json.loads(ln)
            except ValueError: continue
            if m7.get('_hex') and m7.get('timestamp'): seen.setdefault(m7['_hex'], []).append(str(m7['timestamp']))
    def gap(h):   # newest resume in the last 24 h after >= 6 h with no message: {'at', 'silent_h'}
        ts = sorted(set(seen.get(h, [])))
        for i in range(len(ts) - 1, 0, -1):
            if ts[i] < cut: break
            a, b = datetime.datetime.fromisoformat(ts[i - 1].replace('Z', '+00:00')), datetime.datetime.fromisoformat(ts[i].replace('Z', '+00:00'))
            hh = (b - a).total_seconds() / 3600
            if hh >= 6: return {'at': ts[i], 'silent_h': round(hh, 1)}
        return None
    per = {}
    budget = [30000]   # decoded text in latest.json, total chars: the bot caches this file in CacheService (100 KB cap per value)
    def dec(m):
        t = re.sub(r'\n\s+', '\n', m.get('decoded') or decode(m))[:600]
        if len(t) > budget[0]: return ''
        budget[0] -= len(t); return t
    def slim(m):   # what the bot's accuracy gate needs, kept small (CacheService holds 100 KB)
        return {'timestamp': m.get('timestamp'), 'label': m.get('label') or '', 'text': (m.get('text') or '')[:240],
                'airframe': {'tail': (m.get('airframe') or {}).get('tail') or m.get('tail') or ''}, 'dec': dec(m)}
    for m in rows:
        h = m.get('_hex') or ''
        x = per.setdefault(h, {'hex': h, 'country': country(h), 'tail': (m.get('airframe') or {}).get('tail') or m.get('tail') or '',
                               'type': (m.get('airframe') or {}).get('icaoType') or '', 'cs': '', 'n24': 0, 'last': m.get('timestamp'),
                               'dest': None, 'dmsg': None, 'msgs': [], 'mission': '', 'gap': gap(h), 'ini': None})
        x['n24'] += 1
        x['cs'] = x['cs'] or callsign(m.get('text'))
        # 22 Dec 2026 (RCH012, channel 20507): the bot only gets 3 messages per plane, so an older sign-on (callsign + mission) was lost. Hand it over with its time.
        c1, mi = callsign(m.get('text')), re.search(r'/ID\w+,([A-Z0-9]+),([A-Z0-9]{12})(?![A-Z0-9])', m.get('text') or '')
        if c1 and not x.get('id'): x['id'] = [c1, '', m.get('timestamp')]
        if mi and x.get('id') and not x['id'][1] and mi.group(1) == x['id'][0]: x['id'][1] = mi.group(2)
        # newest filed plan with its planned take-off (INI … /AF<from>,<to>/TD<ddhhmm>): later messages push it out of msgs / dmsg (1 Jan 2027)
        if not x['ini'] and INI.search(m.get('text') or ''): x['ini'] = {'timestamp': m.get('timestamp'), 'text': m['text'].strip()[:160]}
        if not x['mission']:
            mm = re.search(r'/ID\w+,[A-Z0-9]*,([A-Z0-9]{8,14})/', m.get('text') or '')
            if mm: x['mission'] = mm.group(1)
        if not x['dest']:
            p = parse(m.get('text'))
            if p: x['dest'] = dict(p, t=m.get('timestamp')); x['dmsg'] = slim(m)
        if len(x['msgs']) < 3: x['msgs'].append(slim(m))
    out = {'t': now.isoformat(timespec='seconds'), 'stats': STATS, 'planes': sorted(per.values(), key=lambda x: str(x['last']), reverse=True),
           'recent': [[m.get('timestamp'), m.get('_hex'), (m.get('airframe') or {}).get('tail') or '', callsign(m.get('text')), m.get('label') or '', (m.get('text') or '')[:240]] for m in rows[:40]]}
    # 27 Nov 2026 (audit item 56): the bot only caches this file under 99,000 characters (it was 122 KB, so it was not cached). Keep it under
    # 95,000: message lists of the planes heard longest ago go first, then their decoded text, then those planes.
    size = lambda: len(json.dumps(out, separators=(',', ':')))
    cut = 0
    for x in reversed(out['planes']):
        if size() <= 95000: break
        if x['msgs']: x['msgs'] = []; cut += 1
    for x in reversed(out['planes']):
        if size() <= 95000: break
        if x.get('dmsg') and x['dmsg'].get('dec'): x['dmsg']['dec'] = ''
    while len(out['planes']) > 1 and size() > 95000: out['planes'].pop(); cut += 1
    if cut: print('latest.json trimmed to', size(), 'chars,', cut, 'plane entries shortened')
    json.dump(out, open(os.path.join(d, 'latest.json'), 'w'), separators=(',', ':'))
    print('latest planes', len(per), 'messages 24h', len(rows))

def selftest():
    assert parse('FPN/ID10284S,RCH253,8JZ63OG2S300/MR3,/RP:DA:EGUN:AA:LLBG:F:BANEM') == {'k': 'flight plan', 'from': 'EGUN', 'to': 'LLBG'}
    assert parse('#MDINI/ID50104A,RCH5040,JBBGDR30D294/MR0,0/AFEGUN,ETAR/TD211650')['to'] == 'ETAR'
    assert parse('POS/ID23503S,RCH253,/DC27102026,202501/MR36,/ET272058/PSN52353E002324,202500,280,EGUN,272037,TUSMU')['eta'] == '272037'
    assert parse('/ETMATYA.TI2/LLER ARR ATIS E 1450Z')['to'] == 'LLER'
    assert parse('#MDWXR/ID60002A,RCH845,AMZA2960C300/MR4,65/MTLLOV,0414') is None   # weather request ≠ destination
    assert parse('KSEA DEP ATIS') is None
    assert parse('POS/ID56069S,,/DC28122026,004652/MR17,/ET280407/PSN24314E055284,004652,290,PPOS,280057,IMLIP') is None
    assert callsign('#MDINI/ID50104A,RCH5040,JBBGDR30D294') == 'RCH5040'
    assert mil('ae07b0') and mil('43c6fa') and not mil('a5d1b9')
    assert country('738a45') == 'IL' and country('154f2a') == 'RU' and country('780a1b') == 'CN' and country('a5d1b9') == ''
    import tempfile
    t = tempfile.mkdtemp(); os.makedirs(os.path.join(t, 'msgs'))
    now = datetime.datetime.now(datetime.timezone.utc)
    with open(os.path.join(t, 'msgs', now.date().isoformat() + '.jsonl'), 'w') as f:
        f.write(json.dumps({'id': 1, '_hex': 'AE07EC', 'timestamp': now.isoformat(), 'label': 'H1', 'text': '#MDINI/ID50104A,RCH5040,JBBGDR30D294/MR0,0/AFEGUN,ETAR/TD211650', 'airframe': {'tail': '96-0002', 'icaoType': 'C17'}}) + '\n')
    latest(t, now)
    L = json.load(open(os.path.join(t, 'latest.json')))
    assert L['planes'][0]['dest']['to'] == 'ETAR' and L['planes'][0]['dmsg']['airframe']['tail'] == '96-0002' and L['planes'][0]['cs'] == 'RCH5040' and L['planes'][0]['country'] == 'US' and len(L['recent']) == 1
    assert L['planes'][0]['ini']['text'].endswith('/TD211650')
    assert L['planes'][0]['mission'] == 'JBBGDR30D294' and L['planes'][0]['gap'] is None
    assert L['planes'][0]['id'] == ['RCH5040', 'JBBGDR30D294', now.isoformat()]
    with open(os.path.join(t, 'msgs', now.date().isoformat() + '.jsonl'), 'a') as f:
        f.write(json.dumps({'id': 2, '_hex': 'AE07EC', 'timestamp': (now - datetime.timedelta(hours=10)).isoformat(), 'label': 'H1', 'text': 'x', 'airframe': {'tail': '96-0002'}}) + '\n')
    latest(t, now); L = json.load(open(os.path.join(t, 'latest.json')))
    assert L['planes'][0]['gap']['silent_h'] == 10.0, L['planes'][0]['gap']
    assert decode({'label': 'H1', 'text': '- #MD/AA USADCXA.AT1.33122AA8'}) == '' or LA   # no tool → no decode, no crash
    # closed days → .gz with the same bytes; a late plain file is appended to the .gz; today stays plain
    old = (now - datetime.timedelta(days=5)).date().isoformat(); po = os.path.join(t, 'msgs', old + '.jsonl')
    open(po, 'w').write('{"id":7,"_hex":"AE07EC","timestamp":"%sT01:00:00Z"}\n' % old)
    compact(t, now)
    assert not os.path.exists(po) and os.path.exists(po + '.gz') and os.path.exists(os.path.join(t, 'msgs', now.date().isoformat() + '.jsonl'))
    open(po, 'w').write('{"id":8,"_hex":"AE07EC","timestamp":"%sT02:00:00Z"}\n' % old)
    assert [json.loads(l)['id'] for l in day_lines(t, old)] == [7, 8]   # gz part + late plain part both read
    compact(t, now)
    assert [json.loads(l)['id'] for l in day_lines(t, old)] == [7, 8] and not os.path.exists(po)
    # paging stops at a page that is all stored; a page with one new message goes on
    calls = []
    def fake(url, headers=None):
        off = int(url.rsplit('offset=', 1)[1]); calls.append(off)
        return {'messages': [{'id': off + i} for i in range(100)]}
    g0 = globals()['get']; globals()['get'] = fake
    try:
        assert len(messages('AE0000', 'k', 'last-day', 10, frozenset(range(0, 1000)))) == 100 and calls == [0]
        calls.clear(); messages('AE0000', 'k', 'last-day', 10, frozenset(range(1, 1000)))
        assert calls == [0, 100], calls      # page 0 had a new id (0) → page 1 read, all stored → stop
        calls.clear(); messages('AE0000', 'k', 'last-day', 3); assert calls == [0, 100, 200]   # no stored ids: as before
    finally:
        globals()['get'] = g0
    print('selftest ok')

if __name__ == '__main__':
    if '--selftest' in sys.argv: selftest()
    else: main(sys.argv[1], '--backfill' in sys.argv)
    # 27 Nov 2026 audit: every Airframes error (expired key, 403, 5xx, timeouts) used to end as "no messages" with a green run. A run with requests but not one HTTP 200 now fails.
    if '--selftest' not in sys.argv:
        _h = STATS.get('http', {})
        if _h and not _h.get('200'): sys.exit('::error::Airframes: no successful request this run (%s) - key expired or service down' % json.dumps(_h))

