#!/usr/bin/env python3
"""Add actual GPU-rendered vector button icons and Lucide menu glyphs.

Run after integrate_v08_visual.py and generation of 20 small PNG assets.
Keeps text fallback and does not change the physical controller mapping.
"""
from pathlib import Path
import sys
if len(sys.argv)!=2:raise SystemExit("usage: integrate_v08_icons.py <source root>")
root=Path(sys.argv[1])/"loader"
impl=root/"include/maizo_v05_impl.h"

def once(s,old,new):
    count=s.count(old)
    if count!=1:raise RuntimeError(f"expected one anchor, found {count}: {old[:96]!r}")
    return s.replace(old,new,1)

s=impl.read_text()
styles=("gc","ps","xbox","switch","generic")
headers="\n".join(f'#include "pad_{style}_{action}_png.h"'
                   for style in styles for action in range(4))
headers+="\n"+'\n'.join(f'#include "{n}_png.h"'
                          for n in ("gamepad_2","search","download","image","info"))
s=once(s,'#include "settings_png.h"',
       '#include "settings_png.h"\n'+headers)
s=once(s,"static GRRLIB_texImg *mz7_icons[4];",
       "static GRRLIB_texImg *mz7_icons[9];")
s=once(s,
       "const u8 *sources[4]={house_png,grid_3x3_png,heart_png,settings_png};",
       "const u8 *sources[9]={house_png,grid_3x3_png,heart_png,settings_png,\n"
       "       gamepad_2_png,search_png,download_png,image_png,info_png};")
s=once(s,"if(which<0||which>=4)return;",
       "if(which<0||which>=9)return;")
prompt=Path("src/maizo_icon_v08.inc").read_text()
s=once(s,"static void MZ7_ButtonBadge(int x,int y,int action)",
       prompt+"\nstatic void MZ7_ButtonBadge(int x,int y,int action)")
s=once(s,"    u32 stroke=0x9297A3FF,fill=0x31343CFF;",
       "    u32 stroke=0x9297A3FF,fill=0x31343CFF;\n"
       "    if(MZ8_PromptIcon(x,y,action))return;")
# Use already-attributed Lucide icons for relevant sections, with placement
# outside the left-aligned headings / active cards.
glyphs={
 'MZ5_Frame("PESQUISAR JOGOS");':5,
 'MZ5_Frame("GERENCIADOR DE IMAGENS");':7,
 'MZ5_Frame("BAIXANDO IMAGENS");':6,
 'MZ5_Frame("CENTRAL DE CONTROLES USB");':4,
 'MZ5_Frame("DIAGNOSTICO USB / HID");':4,
 'MZ5_Frame("TRAPACAS");':8,
 'MZ5_Frame("OPCOES DO JOGO");':8,
}
for anchor,idx in glyphs.items():
    s=once(s,anchor,anchor+f'\n        MZ7_Icon({idx},585,78,25);')
impl.write_text(s)
print("Maizo v0.8: 20 real SVG pad glyphs + nine Lucide icons integrated")
