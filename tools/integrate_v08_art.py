#!/usr/bin/env python3
"""Add local per-game gallery and chosen Home backdrop. Do not invent URLs."""
from pathlib import Path
import sys
if len(sys.argv)!=2:
    raise SystemExit("usage: integrate_v08_art.py <nintendont-source>")
impl=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=impl.read_text()
def once(x,a,b):
    n=x.count(a)
    if n!=1:raise RuntimeError(f"art patch anchor count {n}: {a[:95]!r}")
    return x.replace(a,b,1)

s=once(s,
    "static bool MZ5_Details(const gameinfo *g)",
    "static void MZ8_ArtDetails(const gameinfo *g);\n"
    "static bool MZ5_Details(const gameinfo *g)")
start=s.index("static bool MZ5_Details(const gameinfo *g)")
end=s.index("static void MZ7_CheatsMenu(",start)
b=s[start:end]
b=once(b,
  '        "CONFIG. JOGO","SAVES","FAVORITO"};',
  '        "CONFIG. JOGO","SAVES","FAVORITO","ARTES"};')
b=once(b,"for(i=0;i<5;i++)","for(i=0;i<6;i++)")
b=once(b,"MZ6_Pill(35+i*116,311,108,49,titles[i],i==focus);",
  "MZ6_Pill(31+i*98,311,93,49,titles[i],i==focus);")
b=once(b,"if(FPAD_Left(0))focus=(focus+4)%5;",
  "if(FPAD_Left(0))focus=(focus+5)%6;")
b=once(b,"if(FPAD_Right(0))focus=(focus+1)%5;",
  "if(FPAD_Right(0))focus=(focus+1)%6;")
b=once(b,"if(focus==4)MZ5_Favorite(g);",
  "if(focus==4)MZ5_Favorite(g);\n"
  "            if(focus==5)MZ8_ArtDetails(g);")
s=s[:start]+b+s[end:]
s=once(s,
  "static void MZ8_DrawHomeArt(const gameinfo *g)\n{",
  "static int MZ8_ArtPrefType(const char *id);\n"
  "static const char *MZ8_ArtFolder(int idx);\n"
  "static void MZ8_DrawHomeArt(const gameinfo *g)\n{")
s=once(s,
  '        mz8_home_banner=MZ8_LoadNamedPNG("banners",id);',
  '        mz8_home_banner=MZ8_LoadNamedPNG(\n'
  '            MZ8_ArtFolder(MZ8_ArtPrefType(id)),id);\n'
  '        if(!mz8_home_banner)\n'
  '            mz8_home_banner=MZ8_LoadNamedPNG("banners",id);')
s=once(s,
  "static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)",
  Path("src/maizo_art_v08.inc").read_text()+
  "\nstatic void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)")
impl.write_text(s)
print("Maizo local art gallery: per-game preview and selected Home background")
