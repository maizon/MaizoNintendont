#!/usr/bin/env python3
"""Rasterize original GameCube/PlayStation/Xbox/Switch/generic button prompts.

All 20 pictograms are drawn locally as simple geometric SVG shapes;
no proprietary console artwork is embedded. Wii's GRRLIB consumes the PNG.
"""
from pathlib import Path
from cairosvg import svg2png
import sys
if len(sys.argv)!=2:
    raise SystemExit("usage: generate_pad_icons_v08.py <Wii loader/data>")
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
styles={
 "gc": [("A","#5FC790"),("B","#F16F80"),("X","#C7CDE1"),("Y","#C7CDE1")],
 "ps": [("cross","#63C2EA"),("circle","#F16F80"),("square","#E8A2D6"),("triangle","#A5E2A7")],
 "xbox": [("A","#79CC91"),("B","#F16F80"),("X","#71ACEC"),("Y","#EAD077")],
 "switch": [("A","#EE9EA3"),("B","#E9C77F"),("X","#7BAEE6"),("Y","#87D7A1")],
 "generic": [("1","#CED3DF"),("2","#CED3DF"),("3","#CED3DF"),("4","#CED3DF")],
}
for style,icons in styles.items():
    for i,(label,color) in enumerate(icons):
        before=(f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
                f'viewBox="0 0 64 64"><circle cx="32" cy="32" r="28" '
                f'fill="#2B3039" stroke="{color}" stroke-width="4"/>')
        if label=="cross":
            inner=f'<path d="M23 23L41 41M41 23L23 41" fill="none" stroke="{color}" stroke-width="6" stroke-linecap="round"/>'
        elif label=="circle":
            inner=f'<circle cx="32" cy="32" r="13" fill="none" stroke="{color}" stroke-width="5"/>'
        elif label=="square":
            inner=f'<rect x="20" y="20" width="24" height="24" rx="1" fill="none" stroke="{color}" stroke-width="5"/>'
        elif label=="triangle":
            inner=f'<path d="M32 18L46 44H18Z" fill="none" stroke="{color}" stroke-width="5" stroke-linejoin="round"/>'
        else:
            inner=(f'<text x="32" y="43" text-anchor="middle" '
                   f'font-family="sans-serif" font-size="33" font-weight="bold" '
                   f'fill="{color}">{label}</text>')
        svg=before+inner+"</svg>"
        target=out/f"pad_{style}_{i}.png"
        svg2png(bytestring=svg.encode("utf-8"),write_to=str(target),
                output_width=48,output_height=48)
        assert target.stat().st_size>100
        print("Pad icon:",target.name)
