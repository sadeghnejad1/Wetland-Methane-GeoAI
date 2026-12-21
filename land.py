import json,hashlib
from pathlib import Path
from urllib.request import urlopen
p=Path('data/land.json')
p.parent.mkdir(exist_ok=True)
if not p.exists():
    p.write_bytes(urlopen('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson',timeout=60).read())
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9'
rings=[ring for f in json.loads(p.read_bytes())['features'] for ring in f['geometry']['coordinates']]
path=''.join('M'+' '.join(f'{180+x:.2f},{90-y:.2f}' for x,y in ring)+'Z' for ring in rings)
Path('docs/land.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 180"><path fill="#315863" fill-rule="evenodd" d="{path}"/></svg>',encoding='utf-8')
