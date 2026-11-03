#!/usr/bin/env python3
"""Add a genuine in-process uncompressed AVI RGB24/32 video renderer.

Extends native ABI preview without linking GPLv3 WiiMC code into
GPLv2-only Nintendont. Video decoder is new, small and deliberately limited.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
source=Path("src/maizo_avi_video_v13.inc").read_text()
anchor="static const MZ_MediaModuleV1 *MZ12_GetMediaModule(int category)"
assert s.count(anchor)==1,s.count(anchor)
s=s.replace(anchor,source+"\n"+anchor,1)
old='return category==2?&mz12_photo_module:NULL;'
assert s.count(old)==1
s=s.replace(old,
    'return category==2?&mz12_photo_module:'
    '(category==0?&mz13_avi_module:NULL);',1)
old="Motor WiiMC nativo indisponivel (sem abrir outro .dol)."
assert s.count(old)==1
s=s.replace(old,"Audio pendente. Video: AVI RGB24/32 sem compressao.",1)
p.write_text(s)
print("Maizo: GX AVI video decoder registered; no standalone .dol")
