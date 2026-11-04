#!/usr/bin/env python3
"""Static invariants: launch counter, backup/restore limited to game config."""
from pathlib import Path
import sys
p=(Path(sys.argv[1])/"loader/include/maizo_v05_impl.h").read_text()
s=Path("src/maizo_game_tools_v16.inc").read_text()
for key in ("MZ16_RecordLaunch(&g);","MZ16_BackupRestore(g,0)",
            "MZ16_BackupRestore(g,1)","MZ16_Launches(g)",
            "FPAD_MaizoL()","FPAD_MaizoR()"):
    assert key in p,key
for key in ("MZ16_STAT_MAGIC","stats_%s.dat","MZ16_CopyPref(",
            "sizeof(MZGC_Video)","sizeof(MZ5_Profile)","MZGC_Valid",
            "MZGC_Sum","MZ5_PROFILE_MAGIC"):
    assert key in s,key
assert "f_size(&file)" in s
assert "f_read(&file,buf,length,&rd)" in s
assert "rd!=length" in s and "wr!=length" in s
assert "0xFFFFFFFFu" in s
assert "VideoMode" not in s
print("PASS: launch counter & bounded, validated per-game preferences backups")
