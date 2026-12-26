"""Photos filed under a bare number must not be another aircraft (US Coast Guard HC-130J 2013 ae5dec showed a Swedish jet, 26 Dec 2026)."""
import io, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app
from PIL import Image
b = io.BytesIO(); Image.new('RGB', (40, 30), 'red').save(b, 'PNG'); PIC = b.getvalue()
def slug(s): return {'photos': [{'link': 'https://www.planespotters.net/photo/1/' + s + '?utm_source=api', 'photographer': s, 'thumbnail_large': {'src': 'https://x/' + s + '.png'}}]}
W = {'planespotters.net/pub/photos/hex/ae10e8': slug('2002-fuerza-aerea-paraguayana-consolidated-aircraft-pby-5a-catalina'),
     'planespotters.net/pub/photos/hex/ae10eb': slug('2005-united-states-coast-guard-lockheed-martin-hc-130j-hercules'),
     'planespotters.net/pub/photos/hex/ae57d3': slug('2009-united-states-coast-guard-lockheed-martin-hc-130j-hercules'),
     'planespotters.net/pub/photos/hex/adfe0f': slug('17-03-dominican-republic-air-force-cessna-o-2a-skymaster'),
     'planespotters.net/pub/photos/hex/adfe10': slug('1704-united-states-coast-guard-lockheed-c-130h-hercules-l-382'),
     'planespotters.net/pub/photos/hex/ae223b': slug('2304-united-states-coast-guard-eads-casa-hc-144a-ocean-sentry'),
     'planespotters.net/pub/photos/hex/ae0001': slug('08-8196-united-states-air-force-boeing-c-17a-globemaster-iii'),
     'planespotters.net/pub/photos/reg/2013': slug('20-13-united-arab-emirates-air-force-agustawestland-aw139')}
IMG = {'ae5dec': '2013', 'ae4bf1': '2317', 'adfd86': '94-00259'}
def card(n, alt): return '<div data-photo="%d"><a><img src="https://cdn.jetphotos.com/400/%d.jpg" alt="%s"/></a><a href="/photographer/9/photos">Ann &amp; Bo</a></div>' % (n, n, alt)
JP = {'2013': card(1, '2013 - Dassault Mirage 2000-5 - Taiwan - Air Force') + card(2, '2013 - Lockheed Martin HC-130J Hercules - United States - US Coast Guard (USCG)')}
GOT = []
def fake(r, timeout=0):
    u = r.full_url; GOT.append(u)
    if 'jetphotos.com/registration/' in u: return io.BytesIO(JP.get(u.rsplit('/', 1)[-1], '').encode() if JP else b'')
    for k, v in W.items():
        if u.endswith(k): return io.BytesIO(json.dumps(v).encode())
    if 'pub/photos' in u: return io.BytesIO(b'{"photos":[]}')
    if 'hex-image?hex=' in u:
        s = IMG.get(u[-6:]); return io.BytesIO(('https://hexdb.io/static/aircraft-images/%s.jpg' % s if s else 'n/a').encode())
    if 'flightradar24' in u: return io.BytesIO(b'{}')
    return io.BytesIO(PIC)
urllib.request.urlopen = fake
def go(hx, tc, desc, reg, op=''): im, who, same = app.photo_for({'hex': hx, 'type_code': tc, 'type_desc': desc, 'reg': reg, 'type_op': op, 'type_cands': []}); return who, same
assert go('ae5dec', 'C30J', 'x', '2013', 'US Coast Guard') == ('Dalton Hoch / JetPhotos', False)
assert go('ae4bf1', 'CN35', 'x', '2317', 'US Coast Guard') == ('JetPhotos', False)
app._JP_EXACT.clear(); app._JP.clear()
J0 = 'Lockheed Martin HC-130J Hercules'
assert go('ae5dec', 'C30J', J0, '2013', 'US Coast Guard') == ('Ann & Bo / JetPhotos', False) and GOT[-1].endswith('/2.jpg')   # the exact aircraft, not Taiwan's Mirage 2013
assert go('896c5a', 'C30J', J0, '2013', 'UAE Air Force')[0] != 'Ann & Bo / JetPhotos'
JP.clear(); app._JP.clear(); app._PHOTO.clear(); app._OWN_REG.clear(); app._TYPE_PHOTO.clear()   # JetPhotos has nothing: same-type photo
J = 'Lockheed Martin HC-130J Hercules'
assert go('ae5dec', 'C30J', J, '2013', 'US Coast Guard') == ('2009-united-states-coast-guard-lockheed-martin-hc-130j-hercules', True)
assert go('ae10e8', 'C30J', J, '2002', 'US Coast Guard')[1] is True                       # Catalina refused -> same type
assert go('ae10eb', 'C30J', J, '2005', 'US Coast Guard') == ('2005-united-states-coast-guard-lockheed-martin-hc-130j-hercules', False)
assert go('ae4bf1', 'CN35', 'CASA HC-144A Ocean Sentry', '2317', 'US Coast Guard') == ('2304-united-states-coast-guard-eads-casa-hc-144a-ocean-sentry', True)
assert go('ae223b', 'CN35', 'CASA CN-235', '2304', 'US Coast Guard')[1] is False           # own Coast Guard page always kept
assert go('adfe0f', 'C130', 'Lockheed HC-130H7 Hercules', '1703', 'US Coast Guard') == ('1704-united-states-coast-guard-lockheed-c-130h-hercules-l-382', True)
assert go('ae0001', 'C17', 'BOEING C-17A', '08-8196')[0].startswith('08-8196')            # normal serials unchanged
assert go('adfd86', 'SW4', 'Fairchild C-26', '94-0259') == ('hexdb.io', False)            # PAT71, 27 Oct case
app._PHOTO.clear(); app._OWN_REG.clear()
assert go('ae5dec', 'C30J', '', '2013') == ('', False)                                    # no type known: no photo, never a wrong one
import icons
R = lambda hx, tc, reg, cat='': icons.role({'hex': hx, 'type_code': tc, 'reg': reg, 'category': cat})
assert R('ae4bf1', 'CN35', '2317') == 'MARITIME PATROL' and R('ae4cf7', 'C27J', '2714') == 'MARITIME PATROL'
assert R('ae1234', 'CN35', '96-6042') == 'AIRLIFT' and R('4b8234', 'CN35', '2317') == 'AIRLIFT' and R('ae5dec', 'C30J', '2013', 'SEARCH AND RESCUE') == 'SEARCH AND RESCUE'
print('ok')
