"""Run from the repository root. Uses only Python's standard library."""
from pathlib import Path
import base64, struct, zlib, re

p = Path('package')
info = dict(line.split(' = ', 1) for line in (p/'app.info').read_text('utf8').splitlines() if ' = ' in line)
assert info.get('author') == 'claude'
assert info['catalog_scope'] == 'community'
for lang in ('zh_cn', 'zh_tw', 'en', 'ja'):
    assert info['name_'+lang] and info['description_'+lang]
page = (p/'info.html').read_text('utf8')
assert base64.b64decode(re.search(r'data:image/png;base64,([^"]+)', page)[1]) == (p/'main.png').read_bytes()
for label in ('claude', 'Deskworlds', 'Chase Lean', 'MIT', 'SELECT', 'HOME', info['version']):
    assert label in page
for color in ('reef','pink','jade','amber','moon'):
    assert (p/('main.png' if color == 'reef' else color+'.png')).exists()
    raw = (p/(color+'.pack')).read_bytes()
    pos = 144*16
    for at,n,dx,dy,w,h,nx,ny in struct.iter_unpack('<IIhhBBbb',raw[:pos]):
        assert at == pos and len(zlib.decompress(raw[at:at+n])) == 2*w*h
        pos += n
    assert pos == len(raw)
size = sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
assert size <= 12_000_000, size
print('Release files OK,',size,'bytes')
