"""Generate only the three missing in-betweens per fish from its rendered poses."""
from pathlib import Path
import struct
import zlib
import cv2
import numpy as np

root = Path(__file__).resolve().parents[1] / 'package'
record = struct.Struct('<IIhhBBbb')
yy, xx = np.indices((192, 256), dtype=np.float32)

def frame(data, i):
    at,n,x,y,w,h,nx,ny = record.unpack_from(data, (i-1)*16)
    a = np.frombuffer(zlib.decompress(data[at:at+n]), '<u2').reshape(h,w)
    image = np.zeros((192,256,3), np.uint8)
    image[96+y:96+y+h,128+x:128+x+w] = np.stack([(a>>11)*8,((a>>5)&63)*4,(a&31)*8], axis=2)
    return image, nx, ny

def halfway(a,b):
    gray = [cv2.cvtColor(im,cv2.COLOR_RGB2GRAY) for im in (a,b)]
    def warp(i):
        v = cv2.calcOpticalFlowFarneback(gray[i],gray[1-i],None,.5,4,15,5,5,1.1,0)
        return cv2.remap((a,b)[i], xx-v[:,:,0]*.5, yy-v[:,:,1]*.5, cv2.INTER_LINEAR)
    return cv2.addWeighted(warp(0),.5,warp(1),.5,0)

for color in ('reef','pink','jade','amber','moon'):
    data = (root/(color+'.pack')).read_bytes()
    index,body = bytearray(),bytearray()
    for i,j in [(36,1),(108,73),(144,1)]:
        a,x1,y1 = frame(data,i)
        b,x2,y2 = frame(data,j)
        im = halfway(a,b)
        y,x = np.nonzero(im.max(axis=2))
        l,t = int(x.min()),int(y.min())
        w,h = int(x.max())-l+1,int(y.max())-t+1
        r,g,b = im[t:t+h,l:l+w].astype(np.uint16).transpose(2,0,1)
        pixels = ((r>>3)<<11 | (g>>2)<<5 | (b>>3)).astype('<u2')
        block = zlib.compress(pixels.tobytes(),9)
        index.extend(record.pack(48+len(body),len(block),l-128,t-96,w,h,round((x1+x2)/2),round((y1+y2)/2)))
        body.extend(block)
    (root/(color+'.join')).write_bytes(index+body)
