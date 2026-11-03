#!/usr/bin/env python3
"""Generate 3 seconds of a tiny genuine uncompressed AVI DIB test video.
No ffmpeg dependency. Test asset for the in-process GX AVI backend.
"""
from pathlib import Path
import struct
import sys
w,h,fps,n=96,64,12,36
stride=((w*3+3)//4)*4
size=stride*h
def chunk(tag,body):
    assert len(tag)==4
    return tag+struct.pack("<I",len(body))+body+(b"\0"*(len(body)&1))
def list_chunk(tag,body):
    return chunk(b"LIST",tag+body)
avi_header=struct.pack("<14I",
    1000000//fps,size*fps,0,0x10,n,0,1,size,w,h,0,0,0,0)
# AVIStreamHeader (56 bytes), video stream 0, BI_RGB
stream_header=(b"vids"+b"DIB "+struct.pack("<IHH8I4h",
    0,0,0,0,1,fps,0,n,size,0xffffffff,0,0,0,w,h))
assert len(stream_header)==56,len(stream_header)
bitmap_header=struct.pack("<IiiHHIIiiII",
    40,w,h,1,24,0,size,0,0,0,0)
strl=list_chunk(b"strl",
    chunk(b"strh",stream_header)+chunk(b"strf",bitmap_header))
hdrl=list_chunk(b"hdrl",chunk(b"avih",avi_header)+strl)
frames=[]
for i in range(n):
    frame=bytearray(size)
    for y in range(h):
        for x in range(w):
            p=y*stride+x*3
            frame[p]=((x+i*8)*2)&255       # B
            frame[p+1]=((y+i*4)*3)&255     # G
            frame[p+2]=((x+y+i*3)*2)&255   # R
    frames.append(chunk(b"00db",frame))
movi=list_chunk(b"movi",b"".join(frames))
payload=b"AVI "+hdrl+movi
out=Path(sys.argv[1] if len(sys.argv)>1 else
         "dist/media/videos/maizo_avi_rgb_demo.avi")
out.parent.mkdir(parents=True,exist_ok=True)
out.write_bytes(b"RIFF"+struct.pack("<I",len(payload))+payload)
assert out.stat().st_size>size*n
print("Generated native AVI RGB24 video:",out,out.stat().st_size,"bytes")
