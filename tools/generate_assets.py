#!/usr/bin/env python3
"""Generate small original PNG artwork with the Python standard library."""
from pathlib import Path
import sys,math,struct,zlib
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def png(name,w,h,pixel):
    raw=bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw.extend(pixel(x,y))
    def chk(t,data):
        return struct.pack(">I",len(data))+t+data+struct.pack(">I",zlib.crc32(t+data)&0xffffffff)
    blob=(b"\x89PNG\r\n\x1a\n"+chk(b"IHDR",struct.pack(">2I5B",w,h,8,6,0,0,0))
        +chk(b"IDAT",zlib.compress(raw,9))+chk(b"IEND",b""))
    (out/name).write_bytes(blob)
    print(str(out/name),len(blob),"bytes")
def fallback(x,y):
    t=y/384
    r=int(30+28*t);g=int(31+18*t);b=int(44+42*t)
    # diagonal light
    if abs(x-128)<140 and 100<y<295:
        v=max(0,1-abs(x-128)/128-abs(y-192)/210)
        r+=int(38*v);g+=int(32*v);b+=int(55*v)
    # original 'game cartridge' cube insignia with front face and bevel
    if 67<y<241:
        a=abs(x-127)
        ay=abs(y-151)
        if (a/76+ay/85)<1:
            r+=24;g+=18;b+=40
        if abs(a/78+ay/87-1)<0.055:
            r=174;g=152;b=237
        if abs(x-127)<3 and 151<=y<227:
            r=160;g=134;b=224
        if abs(y-151)<3 and 64<x<190:
            r=160;g=134;b=224
    return max(0,min(255,r)),max(0,min(255,g)),max(0,min(255,b)),255
png("maizo_fallback.png",256,384,fallback)
def background(x,y):
    t=y/480
    r=int(18+12*t);g=int(20+13*t);b=int(25+20*t)
    glow=max(0,1-math.sqrt(((x-528)/340)**2+((y-100)/350)**2))
    return r+int(14*glow),g+int(9*glow),b+int(24*glow),255
png("background.png",640,480,background)
