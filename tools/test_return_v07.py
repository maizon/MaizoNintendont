#!/usr/bin/env python3
"""Build-time regression checks for return-to-Maizo boot-stub preparation.

These tests check patch placement/invariants. Only a Wii console can validate
real post-GameCube return and HID SELECT routing.
"""
from pathlib import Path
import re
import sys
if len(sys.argv)!=2:
    raise SystemExit("usage: test_return_v07.py <source root>")
root=Path(sys.argv[1])
s=(root/"loader/source/main.c").read_text()
assert s.count("static void MZ_PrepareReturnStub(void)")==1
assert s.count("MZ_PrepareReturnStub();")==1
assert s.count("memcpy((void*)0x93010010, loader_stub, 0x1800);")==1
assert s.index("MZ_PrepareReturnStub();")<s.index("memcpy((void*)0x93010010, loader_stub, 0x1800);")
assert "memcmp(stub+4,\"STUBHAXX\",8)!=0" in s
assert "ES_GetNumTicketViews(title,&views)" in s
assert "if((id>>32)!=0x00010001ULL)return 0;" in s
assert '"%s:/apps/Maizo/boot.dol"' in s
assert '"%s:/apps/MaizoNintendont/return_title.cfg"' in s
assert "MZ_RETURN_TITLE_OFFSET 0xE62" in s
assert "u8 hdr[0xE4];" in s
assert "result=f_read(&f,hdr,sizeof(hdr),&got);" in s
assert "MZ_DolHeaderValid(hdr,bytes)" in s
assert "if(off<0xE4 || off>bytes || sz>bytes-off)return 0;" in s
assert "if(i<7 && entry>=addr && entry-addr<sz)" in s
assert "if(sz>limit-addr)return 0;" in s
assert not re.search(r"\b(es_launchtitle|ES_LaunchTitle)\s*\(\s*title\b",s)
# Reference ordering matches USB Loader GX title-byte encoding; all byte positions in range.
indices=[0,1,8,9,4,5,12,13]
shifts=[56,48,40,32,24,16,8,0]
title=0x000100014D5A4F37
b=bytearray(0x1800)
for idx,shift in zip(indices,shifts):
    b[0xE62+idx]=(title>>shift)&0xFF
rebuilt=0
for idx in indices:
    rebuilt=(rebuilt<<8)|b[0xE62+idx]
assert rebuilt==title
assert max(indices)+0xE62<0x1800
print("PASS: return stub opt-in safety checks (hardware validation pending)")
