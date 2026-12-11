"""Check fin continuity in the runtime RGB565 strips, after packing."""
from pathlib import Path
import struct
import numpy as np

def poses(raw):
    size = int.from_bytes(raw[:4],'little')
    for at,n,x,y,w,h,nx,ny in struct.iter_unpack('<IIhhBBbb',raw[:size]):
        a = np.zeros((192,256), np.uint16)
        for top in range(0,h,18):
            left,width = raw[at:at+2]
            rows = min(18,h-top)
            at += 2
            pixels = np.frombuffer(raw,dtype='<u2',count=rows*width,offset=at)
            ix,iy = 128+x+left,96+y+top
            a[iy:iy+rows,ix:ix+width] = pixels.reshape(rows,width)
            at += 2*rows*width
        yield np.stack([(a>>11)*8, ((a>>5)&63)*4, (a&31)*8],axis=2).astype(np.int16)

def tail_delta(frames, i, j, facing):
    # Compare the region behind the peduncle in local coordinates.
    tail = slice(0,96) if facing==1 else slice(160,None)
    return int(np.abs(frames[i][:,tail]-frames[j][:,tail]).sum())

if __name__=='__main__':
    for p in Path('package').glob('*.pack'):
        frames=list(poses(p.read_bytes()))
        assert len(frames)==168
        ratios=[]
        for i,j,sign in ((35,0,1),(119,84,-1),(83,84,-1),(167,0,1)):
            before=tail_delta(frames,i-1,i,sign)
            after=tail_delta(frames,j,j+1,sign)
            seam=tail_delta(frames,i,j,sign)
            ratio=seam/((before+after)/2)
            assert .7 < ratio < 1.3,(p,i,j,ratio)
            ratios.append(round(ratio,3))
        print(p.name,ratios)
