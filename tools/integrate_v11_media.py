#!/usr/bin/env python3
"""Paged Media directory scanning without keeping thousands of names in Wii RAM."""
from pathlib import Path
import re,sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
src=Path("src/maizo_v11_pager.inc").read_text()
def bounds(txt,name):
    m=re.search(r"(?m)^static void "+name+r"\s*\(",txt)
    assert m,name
    a=m.start();pos=txt.index("{",m.end());d=0
    for i in range(pos,len(txt)):
        if txt[i]=="{":d+=1
        elif txt[i]=="}":
            d-=1
            if d==0:return a,i+1
    raise AssertionError(name)
pos=s.index("static void MZ11_MediaScan(void)")
s=s[:pos]+src[:src.index("static void MZ11_MediaScan(void)")]+s[pos:]
for name in ("MZ11_MediaScan","MZ11_MediaMove"):
    a,b=bounds(s,name)
    c,d=bounds(src,name)
    s=s[:a]+src[c:d]+s[b:]
s=s.replace("    MZ11_MediaScan();\n}\nstatic void MZ11_MediaMove",
            "    mz11_media_page=0;mz11_media_pos=0;\n    MZ11_MediaScan();\n}\nstatic void MZ11_MediaMove",1)
# Directory changes start at the first page.
anchor="    mz11_media_depth++;\n    MZ11_MediaScan();"
assert s.count(anchor)==1
s=s.replace(anchor,"    mz11_media_depth++;\n"
                   "    mz11_media_page=0;mz11_media_pos=0;\n"
                   "    MZ11_MediaScan();",1)
anchor="    mz11_media_depth--;\n    MZ11_MediaScan();"
assert s.count(anchor)==1
s=s.replace(anchor,"    mz11_media_depth--;\n"
                   "    mz11_media_page=0;mz11_media_pos=0;\n"
                   "    MZ11_MediaScan();",1)
s=s.replace('    PrintFormat(11,ac,35,415,"%.90s",mz11_media_message);',
            '    PrintFormat(11,MZ10_SOFT,483,171,"%d/%d",'
            ' mz11_media_total?mz11_media_page*MZ11_MEDIA_MAX+'
            ' mz11_media_pos+1:0,mz11_media_total);\n'
            '    PrintFormat(11,ac,35,415,"%.90s",mz11_media_message);',1)
p.write_text(s)
print("Media paging enabled; bounded 48 entries per RAM page")
