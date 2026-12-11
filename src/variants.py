"""Build three pigment maps for the original rig. No on-device filters."""
from pathlib import Path
import base64
import re
import struct
import zlib
import numpy as np
from PIL import Image

package = Path(__file__).resolve().parents[1] / 'package'
record = struct.Struct('<IIhhBBbb')
source = (package / 'reef.pack').read_bytes()
if int.from_bytes(source[:4], 'little') != 168*16:
    raise SystemExit("Run build.py to generate intermediate poses before recoloring.")
icon = Image.open(package / 'main.png').convert('RGB')

# Each row gives shadow, midtone and highlight for fin rays and body scales.
palettes = {
    'jade': (['230f25','a44922','ffbc43','fff0ac'], ['030c24','003c51','00b997','62fff2']),
    'amber': (['2d0622','a91843','fc5324','ffca50'], ['0a0621','271052','6420b2','d585ff']),
    'moon': (['120835','422580','9562eb','ffeaff'], ['010f25','04377d','00bde5','aeffff']),
}

def pigment(rgb, palette):
    rgb = rgb.astype(float)/255
    r,g,b = rgb.T
    v = rgb.max(axis=1)
    weight = np.clip(.5+2*(r-b),0,1)[:,None]
    def ramp(stops):
        colors = np.array([list(bytes.fromhex(c)) for c in stops])
        return np.stack([np.interp(v,[0,.38,.78,1],c) for c in colors.T],axis=1)
    fish = ramp(palette[0])*weight + ramp(palette[1])*(1-weight)
    # Preserve the original bright scales, pupils, translucency and black matte.
    white = np.clip((rgb.min(axis=1)-.36)*1.45,0,.85)[:,None]
    # Use the desaturated highlights as a third, pearlescent pigment.
    pearl = np.clip((g-.28)*1.45,0,1)[:,None]
    if palette == palettes['moon']:
        pearl = np.maximum(pearl, np.clip((v[:,None]-.83)*5,0,.95)*weight)
    fish += (255-fish)*np.maximum(white,pearl*(.68 if palette == palettes['moon'] else .30))
    return (fish*np.minimum(1,v[:,None]*4)).astype(np.uint8)

codes = np.arange(65536,dtype=np.uint32)
pixels = np.stack([(codes>>11)*255//31, ((codes>>5)&63)*255//63, (codes&31)*255//31],axis=1)
for name, palette in palettes.items():
    r,g,b = pigment(pixels,palette).astype(np.uint16).T
    lut = ((r>>3)<<11 | (g>>2)<<5 | (b>>3)).astype('<u2')
    index, frames = bytearray(), bytearray()
    for at,n,*pose in record.iter_unpack(source[:168*record.size]):
        data = np.frombuffer(zlib.decompress(source[at:at+n]),dtype='<u2')
        block = zlib.compress(lut[data].tobytes(), 9)
        index.extend(record.pack(168*record.size+len(frames),len(block),*pose))
        frames.extend(block)
    (package/(name+'.pack')).write_bytes(index+frames)
    arr = np.asarray(icon)
    Image.fromarray(pigment(arr.reshape(-1,3),palette).reshape(arr.shape)).save(package/(name+'.png'))
    print(name,len(index)+len(frames))

# Keep the self-contained store icon byte-identical after a source rebuild.
page = package / 'info.html'
encoded = base64.b64encode((package/'main.png').read_bytes()).decode('ascii')
html = re.sub(r'data:image/png;base64,[A-Za-z0-9+/=]+', 'data:image/png;base64,'+encoded, page.read_text('utf8'), count=1)
page.write_text(html, encoding='utf8', newline='\n')
