#!/usr/bin/env python3
"""Verify v0.8 graphic assets and integration before building Wii DOL."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
s=(root/"include/maizo_v05_impl.h").read_text()
data=root/"data"
for style in ("gc","ps","xbox","switch","generic"):
    for n in range(4):
        name=f"pad_{style}_{n}"
        assert (data/(name+".png")).stat().st_size>100,name
        assert s.count('#include "'+name+'_png.h"')==1,name
        assert name+"_png" in s,name
for icon in ("gamepad_2","search","download","image","info",
             "house","grid_3x3","heart","settings"):
    assert (data/(icon+".png")).stat().st_size>100,icon
    assert icon+"_png" in s,icon
assert "static GRRLIB_texImg *mz7_icons[9];" in s
assert "mz8_prompt_textures[5][4]" in s
assert "MZ8_PromptIcon(x,y,action)" in s
assert "MZ7_Icon(4,585,78,25);" in s
assert "MZ7_Icon(8,585,78,25);" in s
print("PASS: 20 vector button pictograms, 9 Lucide glyphs and GX cache integration")
