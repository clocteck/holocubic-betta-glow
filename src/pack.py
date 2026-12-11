"""Run from the render directory after node render.cjs. Requires numpy and opencv-python."""
import cv2, json, struct, zlib
import numpy as np
from pathlib import Path
noses=json.loads(Path('noses.json').read_text())
assert len(noses)==168
# Reject jumps at the four allowed loop boundaries before packing.
coords=np.asarray(noses,dtype=float)
tail=coords[:,2:].copy()
tail[:,0]+=.88*coords[:,0]
for end,start in [(35,0),(119,84),(83,84),(167,0)]:
    assert np.linalg.norm(tail[end]-tail[start])<3
assert np.linalg.norm(np.diff(tail,axis=0),axis=1).max()<10
index=bytearray()
payload=bytearray()
for i,(nx,ny,tx,ty) in enumerate(noses):
    frame=cv2.imread(f'frames/{i}.png')
    assert frame.shape==(192,256,3)
    y,x=np.where(frame.max(axis=2)>12)
    left,top=int(x.min())-2,int(y.min())-2
    w,h=int(x.max())-left+3,int(y.max())-top+3
    assert 0<left and 0<top and left+w<=256 and top+h<=192
    b,g,r=cv2.split(frame[top:top+h,left:left+w].astype(np.uint16))
    rgb=((r>>3)<<11 | (g>>2)<<5 | (b>>3)).astype('<u2').tobytes()
    # Clear near-black dither in the matte, including tiny values around the fins.
    raster=np.frombuffer(rgb,dtype='<u2').copy()
    raster[np.maximum.reduce([r,g,b]).ravel()<=12]=0
    rgb=raster.tobytes()
    block=zlib.compress(rgb,6)
    assert zlib.decompress(block)==rgb
    index.extend(struct.pack('<IIhhBBbb',168*16+len(payload),len(block),left-128,top-96,w,h,nx,ny))
    payload.extend(block)
Path('betta.pack').write_bytes(index+payload)
print('bytes',len(index+payload),'nose',noses[::12])
