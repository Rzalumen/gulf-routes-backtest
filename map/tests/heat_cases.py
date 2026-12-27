"""HEAT WATCH card cases. python3 tests/heat_cases.py <out dir>  (satellite picture replaced by a plain one: no network needed)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import app, heatcard
from PIL import Image
heatcard.satellite = lambda x0, y0, x1, y1, w, h, timeout=9: Image.new('RGB', (w, h), '#46584a')
C = {
 'as_salif': dict(title='Heat Source Has Moved', place='Red Sea · Yemen coast · 65 km NW of Al Hudaydah', lat=15.3107, lon=42.6497, sea=1, hot=14.88, total=43.7, first='25 DEC 23:09', last='26 DEC 21:54', passes=5, bright=349, conf='High',
    pts=[[15.31013,42.65546,0,0],[15.31069,42.6497,0,0],[15.31092,42.65488,0,0],[15.31152,42.64912,0,0],[15.2711,42.6559,0,1],[15.272,42.6509,0,1]]),
 'hormuz': dict(title='New Heat At Sea', place='Oman coast · Khasab', lat=26.1733, lon=56.0648, sea=1, hot=13.4, total=45, first='07 NOV 23:05', last='07 NOV 23:05', passes=1, conf='Medium', pts=[[26.1733,56.0648,0,0],[26.176,56.068,0,0]]),
 'ahvaz': dict(title='New Large Fire Or Heat', place='Iran · 56 km SW of Ahvaz', lat=31.0194, lon=48.22, sea=0, hot=375, total=1240, first='22 DEC 10:40', last='22 DEC 12:06', passes=2, bright=367, conf='High', pts=[[31.0194,48.22,1,0],[31.021,48.223,0,0]]),
 'natanz': dict(title='Heat At A Nuclear Site', place='Iran · Natanz enrichment plant', lat=33.7256, lon=51.7259, sea=0, hot=5, total=5, first='22 DEC 10:40', last='22 DEC 10:40', passes=1, conf='Medium', pts=[[33.7256,51.7259,0,0]]),
 'gulf': dict(title='Heat Still Burning', place='Persian Gulf', lat=27.2, lon=51.0, sea=1, hot=22, total=60, first='20 DEC 10:40', last='22 DEC 10:40', passes=9, conf='High', pts=[]),
}
for n, d in C.items():
    b = heatcard.draw(d, app); open(os.path.join(sys.argv[1], n + '.png'), 'wb').write(b); print(n, len(b))
