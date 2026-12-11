"""Convert build intermediates to lossless raw RGB565 strips for HoloCubic."""
import struct
from pathlib import Path
import zlib
import numpy as np

root = Path(__file__).resolve().parents[1] / 'package'
record = struct.Struct('<IIhhBBbb')
for color in ('reef','pink','jade','amber','moon'):
    index, body = bytearray(), bytearray()
    for suffix, count in (('.pack',144),('.join',3)):
        source = (root/(color+suffix)).read_bytes()
        assert int.from_bytes(source[:4],'little') == count*16
        for at,n,dx,dy,w,h,nx,ny in record.iter_unpack(source[:count*16]):
            raw = zlib.decompress(source[at:at+n])
            image = np.frombuffer(raw,dtype='<u2').reshape(h,w)
            check = np.zeros_like(image)
            block = bytearray()
            # The canvas is cleared to black each frame. Omit only zero margins.
            for top in range(0,h,18):
                stripe = image[top:top+18]
                xs = np.flatnonzero(stripe.any(axis=0))
                left,right = (int(xs[0]),int(xs[-1])+1) if len(xs) else (0,0)
                block.extend((left,right-left))
                block.extend(stripe[:,left:right].tobytes())
                check[top:top+18,left:right] = stripe[:,left:right]
            assert check.tobytes() == raw
            index.extend(record.pack(147*16+len(body),len(block),dx,dy,w,h,nx,ny))
            body.extend(block)
    print(color,len(index)+len(body))
    (root/(color+'.pack')).write_bytes(index+body)
    (root/(color+'.join')).unlink()
