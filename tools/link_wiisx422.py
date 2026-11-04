#!/usr/bin/env python3
"""Link WiiSX 4.2.2 PCSX-ReARMed/Unai as a STATIC libretro core.

The upstream WiiSX 4.2.2 fork is pinned to Git commit
322d8db0bcc9ae09f6b776b5930452360ea02863.
No executable .dol is produced for WiiSX, only a single MAIZO boot.dol.
"""
from pathlib import Path
import shutil,sys
base=Path(sys.argv[1])
root=base/"loader"
core=base/"wiisx422/pcsx_rearmed/pcsx_rearmed_libretro_wii.a"
assert core.is_file() and core.stat().st_size>0,"WiiSX core archive missing"
target=root/"extlibs/lib/libmaizo_ps1.a"
target.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(core,target)

src=base/"wiisx422/pcsx_rearmed/deps/libretro-common/include/libretro.h"
assert src.is_file()
shutil.copyfile(src,root/"include/libretro.h")

p=root/"include/maizo_v05_impl.h"
s=p.read_text()
marker='#include "maizo_ps1_backend_v1.h"'
assert s.count(marker)==1,("Native PS1 backend header marker",s.count(marker))
s=s.replace(marker,
    marker+"\n"+Path("src/maizo_ps1_libretro_runtime.inc").read_text(),1)
p.write_text(s)

m=root/"Makefile"
text=m.read_text()
import re
pattern=r"(?m)^(LIBS\s*:=\s*)"
assert len(re.findall(pattern,text))==1,"Cannot locate linker libraries"
text=re.sub(pattern,r"\g<1>-lmaizo_ps1 ",text,count=1)
m.write_text(text)
print("WiiSX PCSX-ReARMed/Unai linked as static native libretro core; one DOL")
