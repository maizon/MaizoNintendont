#!/usr/bin/env python3
"""Maizo v0.8 visual pass: GX carousel tween, optional art and visual prefs.

All drawing stays in the original 640x480 GRRLIB pipeline; no gameplay hook.
Apply after integrate_v08_hid.py. Fail hard if the upstream anchors move.
"""
from pathlib import Path
import sys
if len(sys.argv)!=2:raise SystemExit("usage: integrate_v08_visual.py <source root>")
root=Path(sys.argv[1])/"loader"
impl=root/"include/maizo_v05_impl.h"
menu=root/"source/menu.c"

def once(s,old,new):
    n=s.count(old)
    if n!=1:raise RuntimeError("expected one anchor, found %d for %r"%(n,old[:96]))
    return s.replace(old,new,1)

s=impl.read_text()
functions=Path("src/maizo_visual_v08.inc").read_text()
# Make declarations available to the earlier v0.7 drawing routines, leaving
# implementation in one independent source file included before quickmenu.
variables=[
 "static int mz8_visual_loaded=0;",
 "static int mz8_theme=0,mz8_accent=0,mz8_cover_scale=100,mz8_spacing=175;",
 "static int mz8_slide_frames=0,mz8_slide_dir=0,mz8_previous_pos=-1;",
 "static int mz8_marquee=0;",
 "static unsigned int mz8_tick=0;",
 "static GRRLIB_texImg *mz8_logo=NULL,*mz8_home_banner=NULL;",
 "static char mz8_art_id[7]={0};",
 "static char mz8_art_root[4]={0};",
]
for line in variables:
    if functions.count(line)!=1:raise RuntimeError("missing visual declaration "+line)
    functions=functions.replace(line,"",1)
prefix=("\n".join(variables)
       +"\nstatic u32 MZ8_AccentColor(void);\n"
       +"static void MZ8_LoadVisual(void);\n"
       +"static void MZ8_DrawHomeArt(const gameinfo *g);\n"
       +"static int MZ8_NeedsRedraw(void);\n")
s=once(s,"static void MZ6_Gradient(",prefix+"static void MZ6_Gradient(")
s=once(s,
  "selected?0xA5A8CFFF:0x41444CFF",
  "selected?MZ8_AccentColor():0x41444CFF")
s=once(s,
    "    MZ7_Gradient(0,0,640,480,30,40);",
    "    MZ8_LoadVisual();\n"
    "    if(mz8_theme==0)MZ7_Gradient(0,0,640,480,30,40);\n"
    "    else if(mz8_theme==1)MZ7_Gradient(0,0,640,480,24,34);\n"
    "    else MZ7_Gradient(0,0,640,480,12,20);")
home_start=s.index("static void MZ7_DrawHome(MenuCtx *ctx)")
home_end=s.index("static void MZ5_DrawLibrary(MenuCtx *ctx)",home_start)
block=s[home_start:home_end]
block=once(block,
    "    const char *name=\"Nenhum jogo\";",
    "    const char *name=\"Nenhum jogo\";\n"
    "    char movingTitle[44]={0};")
block=once(block,
    "    if(n)name=ctx->games.gi[ids[focus]].Name;",
    "    if(n)name=ctx->games.gi[ids[focus]].Name;\n"
    "    if(!name)name=\"Jogo\";\n"
    "    if(mz8_previous_pos>=0 && mz8_previous_pos!=pos){\n"
    "        mz8_slide_frames=12;\n"
    "        mz8_slide_dir=(pos>mz8_previous_pos)?1:-1;\n"
    "    }\n"
    "    mz8_previous_pos=pos;\n"
    "    mz8_tick++;\n"
    "    if(strlen(name)>35){\n"
    "        unsigned int max=(unsigned int)strlen(name)-35;\n"
    "        unsigned int shift=(mz8_tick/9)%(max+18);\n"
    "        if(shift>max)shift=max;\n"
    "        snprintf(movingTitle,sizeof(movingTitle),\"%.35s\",name+shift);\n"
    "        mz8_marquee=1;\n"
    "    }else{\n"
    "        mz8_marquee=0;\n"
    "        snprintf(movingTitle,sizeof(movingTitle),\"%.42s\",name);\n"
    "    }")
block=once(block,
    '    MZ5_Frame("INICIO");',
    '    MZ5_Frame("INICIO");\n'
    '    if(n)MZ8_DrawHomeArt(&ctx->games.gi[ids[focus]]);')
block=once(block,
    '    PrintFormat(20,0xF5F5F7FF,34,88,"%.43s",name?name:"Jogo");',
    '    PrintFormat(20,0xF5F5F7FF,34,88,"%s",movingTitle);')
# Home carousel now uses five samples during the 12-frame translation,
# including off-screen neighbors. The texture cache has 10 available slots.
a=block.index("    for(i=-1;i<=1;i++){")
b=block.index("    if(!n)PrintFormat(",a)
cards='''    for(i=-2;i<=2;i++){
        int ordinal=focus+i,idx,x,y,h,w;
        int offset=(mz8_slide_frames*mz8_spacing*mz8_slide_dir)/12;
        if(ordinal<0||ordinal>=n)continue;
        idx=ids[ordinal];
        w=149*mz8_cover_scale/100;
        h=(i==0?232:208)*mz8_cover_scale/100;
        x=320-w/2+i*mz8_spacing+offset;
        y=(i==0?155:170)-(mz8_cover_scale-100)/3;
        MZ7_DrawCoverCard(&ctx->games.gi[idx],i+2,
            x,y,w,h,i==0);
    }
    if(mz8_slide_frames>0)mz8_slide_frames--;
'''
block=block[:a]+cards+block[b:]
s=s[:home_start]+block+s[home_end:]
s=once(s,
    "    cols=mz7_columns;",
    "    mz8_marquee=0;\n    cols=mz7_columns;")
s=once(s,
    "static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)",
    functions+"\nstatic void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)")
s=once(s,
    '        "Restaurar visual v0.7","Sair das configuracoes"',
    '        "Restaurar visual v0.7","Sair das configuracoes",\n'
    '        "Ajustes visuais v0.8"')
s=once(s,
    "        0,0,0,0,4,2,2,4,3,1,1,1,6,5,0,5,5,6,6",
    "        0,0,0,0,4,2,2,4,3,1,1,1,6,5,0,5,5,6,6,5")
s=once(s,"for(i=0;i<19;i++){","for(i=0;i<20;i++){")
s=once(s,"do{k=(k+dir+19)%19;}","do{k=(k+dir+20)%20;}")
s=once(s,"        if(focus==18)break;",
    "        if(focus==18)break;\n        if(focus==19)MZ8_VisualMenu();")
impl.write_text(s)
s=menu.read_text()
old="                      ctx.redraw=false;"
s=once(s,old,old+"\n"
       "                      /* Continue rendering only while a visual transition\n"
       "                       * or a long-title marquee is actively animating. */\n"
       "                      if(ctx.menuMode==0 && MZ8_NeedsRedraw())ctx.redraw=true;")
menu.write_text(s)
print("Maizo v0.8: 12-frame GPU cover tween, art, marquee, 3 themes & configurable layout")
