#!/usr/bin/env python3
"""Rasterize a small, attributed subset of Lucide SVGs for libogc/GX."""
from pathlib import Path
import sys
from cairosvg import svg2png

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
names=("house","grid-3x3","heart","settings","gamepad-2",
       "search","download","image","info")
for name in names:
    svg=(root/"assets/icons"/(name+".svg")).read_text()
    svg=svg.replace("currentColor","#E6E8ED")
    png_name=name.replace("-","_")+".png"
    svg2png(bytestring=svg.encode("utf-8"),write_to=str(out/png_name),
            output_width=48,output_height=48)
    print("Icone Lucide:",png_name)
