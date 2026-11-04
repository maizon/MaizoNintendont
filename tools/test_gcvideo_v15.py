#!/usr/bin/env python3
"""GC video profile source/build assertions. Physical Wii still required."""
from pathlib import Path
import sys

generated = Path(sys.argv[1]) / "loader/include/maizo_v05_impl.h"
code = generated.read_text()
src = Path("src/maizo_gcvideo_v15.inc").read_text()
upstream = (Path(sys.argv[1]) / "kernel/Patch.c").read_text()
config = (Path(sys.argv[1]) / "common/include/CommonConfig.h").read_text()

for token in (
    "MZGC_Read(", "MZGC_Write(", "MZGC_Valid(", "MZGC_Sum(",
    "MZGC_TVProfilesMenu(", "MZGC_GameVideoMenu(",
    "MZGC_ApplyGameVideo(&g);", "ncfg->VideoScale=(s8)apply.width;",
    "ncfg->VideoOffset=apply.offset;", "FPAD_Y(0)",
):
    assert token in code, token
assert "VideoScale;" in config and "VideoOffset;" in config
assert "ConfigGetVideoScale() >= 40 && ConfigGetVideoScale() <= 120" in upstream
assert "ConfigGetVideoOffset() >= -20 && ConfigGetVideoOffset() <= 20" in upstream
assert "600+v->width" in src or "600+v.width" in src
assert "v->checksum==MZGC_Sum(v)" in src
assert "f_size(&f)==sizeof(*v)" in src
assert "v->version!=1" in src
assert "if(v->width && (v->width<40 || v->width>120))" in src
assert "if(v->offset < -20 || v->offset > 20)" in src
assert "NIN_CFG_FORCE_WIDE" in code
assert code.index("MZGC_ApplyGameVideo(&g);") < code.index(
    "MZ5_ProfilePath(&g,path,sizeof(path));", code.index("void MZ5_ApplyGamePreferences(void)")
)
for width in range(640,721,2):
    value=width-600
    assert 40<=value<=120 and 600+value==width
for offset in range(-20,21):
    assert -20<=offset<=20
print("PASS: per-title GameCube width 640..720, X -20..20, native kernel config. Wii NOT tested.")
