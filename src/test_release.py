"""Run from the repository root. Uses only Python's standard library."""
from pathlib import Path
import base64, struct, re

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
    pos = 147*16
    for at,n,dx,dy,w,h,nx,ny in struct.iter_unpack('<IIhhBBbb',raw[:pos]):
        assert at == pos
        cursor = at
        for top in range(0,h,18):
            left,width = raw[cursor:cursor+2]
            assert left+width <= w
            cursor += 2+width*min(18,h-top)*2
        assert cursor == at+n
        pos += n
    assert pos == len(raw)
size = sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
assert size < 20_000_000, size
print('Release files OK,',size,'bytes')
