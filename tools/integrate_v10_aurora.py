#!/usr/bin/env python3
"""Integrate uploaded Maizo Aurora v1.0 visual primitives in the real loader.

Uses VSync-driven native GX draws, 20-frame cubic horizontal interpolation and
bounded game-cover texture caching. No GameCube kernel or HID modification.
"""
from pathlib import Path
import re
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: integrate_v10_aurora.py <nintendont-source>")

impl = Path(sys.argv[1]) / "loader/include/maizo_v05_impl.h"
s = impl.read_text()
source = Path("src/maizo_v10_aurora.inc").read_text()
assert source.count("/*@@EARLY@@*/") == 1
assert source.count("/*@@LATE@@*/") == 1
early, late = source.split("/*@@LATE@@*/")
early = early.split("/*@@EARLY@@*/", 1)[1]

def once(text, old, new):
    n = text.count(old)
    if n != 1:
        raise RuntimeError("v10 expected 1 anchor, got %d: %r" % (n, old[:110]))
    return text.replace(old, new, 1)

def bounds(text, name):
    match = re.search(r"(?m)^static\s+(?:void|int|u32|bool)\s+" +
                      re.escape(name) + r"\s*\(", text)
    if not match:
        raise RuntimeError("v10 missing function " + name)
    beginning = match.start()
    opening = text.find("{", match.end())
    semicolon = text.find(";", match.end())
    if opening < 0 or (semicolon >= 0 and semicolon < opening):
        raise RuntimeError("v10 unexpected prototype " + name)
    level = 0
    for pos in range(opening, len(text)):
        if text[pos] == "{":
            level += 1
        elif text[pos] == "}":
            level -= 1
            if level == 0:
                return beginning, pos+1
    raise RuntimeError("v10 unclosed definition " + name)

def getdef(text, name):
    a, b = bounds(text, name)
    return text[a:b]

def replacefn(text, name):
    a, b = bounds(text, name)
    candidate = getdef(early if name in ("MZ6_Panel", "MZ6_Pill") else late, name)
    return text[:a] + candidate + text[b:]

# The v0.8 accent prototype already precedes the old v0.7 panel primitives.
primitives = early[early.index("#define MZ10_INK"):early.index("static void MZ6_Panel(")]
s = once(s, "static void MZ6_Panel(", primitives+"\nstatic void MZ6_Panel(")
for n in ("MZ6_Panel", "MZ6_Pill"):
    s = replacefn(s, n)

# Background and header must precede the older footers and frame, not be
# appended after users of MZ5_Frame.
prelude = late[late.index("static void MZ8_LoadPadProfile(void);"):
               late.index("static void MZ5_RenderFooter(")]
s = once(s, "static void MZ5_RenderFooter(",
         prelude+"\nstatic void MZ5_RenderFooter(")
for n in ("MZ5_RenderFooter", "MZ7_FooterControls",
          "MZ5_Frame", "MZ5_Card", "MZ5_ScreenMessage"):
    s = replacefn(s, n)

# The source contains the actual Aurora tile renderer, sidebar and carousel.
tile_start = late.index("/* ---- cover tile")
tile_end = late.index("/* ---- modal message", tile_start)
s = once(s, "static void MZ7_DrawCoverCard(",
         late[tile_start:tile_end]+"\nstatic void MZ7_DrawCoverCard(")

# Endpoints are controlled by the original Nintendont video mode.
# A 60 Hz signal gets one GX frame per VSync; PAL 50 Hz remains 50 Hz.
slide = r"""
#define MZ10_SCROLL_FRAMES 20
static int mz10_scroll_frames=0,mz10_scroll_dir=0,mz10_last_pos=-1;
static int MZ10_CubicOffset(int frames,int dir,int step)
{
    int elapsed=MZ10_SCROLL_FRAMES-frames;
    int progress;
    if(elapsed<0)elapsed=0;
    if(elapsed>MZ10_SCROLL_FRAMES)elapsed=MZ10_SCROLL_FRAMES;
    /* Smoothstep: 3t^2 - 2t^3 in fixed-point units of 1/1000. */
    progress=(elapsed*elapsed*
       (3*MZ10_SCROLL_FRAMES-2*elapsed)*1000)/
       (MZ10_SCROLL_FRAMES*MZ10_SCROLL_FRAMES*MZ10_SCROLL_FRAMES);
    return -dir*step*(1000-progress)/1000;
}
static GRRLIB_texImg *MZ10_CachedCover(const gameinfo *g,int slot)
{
    char id[7]={0};
    if(slot<0||slot>=MZ_PAGE||!g||!mz_cover_enabled||!MZ_Id(g,id))
        return NULL;
    if(strcmp(mz_texid[slot],id)){
        if(mz_tex[slot])GRRLIB_FreeTexture(mz_tex[slot]);
        mz_tex[slot]=MZ_LoadCover(g);
        memcpy(mz_texid[slot],id,7);
    }
    return mz_tex[slot];
}
"""
s = once(s, "static void MZ7_DrawHome(MenuCtx *ctx)\n{",
         slide+"\nstatic void MZ7_DrawHome(MenuCtx *ctx)\n{")

home = r"""static void MZ7_DrawHome(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,focus=0,pos=ctx->games.posX+ctx->games.scrollX;
    int gap,scale,offset;
    char title[44]={0},id[7]={0};
    const char *name="Nenhum jogo";
    MZ10_Tile tiles[5];
    memset(tiles,0,sizeof(tiles));
    MZ7_Load();
    MZ8_LoadVisual();
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    if(n){
        name=ctx->games.gi[ids[focus]].Name;
        if(!name)name="Jogo";
        MZ_Id(&ctx->games.gi[ids[focus]],id);
    }
    mz8_tick++;
    if(strlen(name)>35){
        unsigned int max=(unsigned int)strlen(name)-35;
        unsigned int shift=(mz8_tick/10)%(max+25);
        if(shift>max)shift=max;
        snprintf(title,sizeof(title),"%.35s",name+shift);
        mz8_marquee=1;
    }else{
        snprintf(title,sizeof(title),"%.42s",name);
        mz8_marquee=0;
    }
    if(n&&mz10_last_pos>=0&&pos!=mz10_last_pos){
        int movement=focus;
        /* Circular wrap is still a single step when the user uses D-pad. */
        int raw=pos-mz10_last_pos;
        if(raw!=0)movement=raw;
        mz10_scroll_dir=(movement>=0)?1:-1;
        mz10_scroll_frames=MZ10_SCROLL_FRAMES;
    }
    mz10_last_pos=pos;
    gap=MZ10_HomeGap(mz8_spacing);
    scale=mz8_cover_scale;
    offset=MZ10_CubicOffset(mz10_scroll_frames,mz10_scroll_dir,
                            MZ10_HomeStep(scale,gap));
    MZ5_Frame("INICIO");
    if(n)MZ8_DrawHomeArt(&ctx->games.gi[ids[focus]]);
    MZ10_HomeHero(title,id,focus,n);
    for(i=0;i<5;i++){
        int ordinal=focus+i-2,idx;
        char gameid[7]={0};
        MZ10_Tile *t=&tiles[i];
        if(ordinal<0||ordinal>=n)continue;
        idx=ids[ordinal];
        t->on=true;
        t->name=ctx->games.gi[idx].Name;
        t->focused=(i==2);
        t->tex=MZ10_CachedCover(&ctx->games.gi[idx],i);
        if(MZ_Id(&ctx->games.gi[idx],gameid))
            t->fav=MZ5_ListHas(mz5_favorites,mz5_favorites_n,gameid);
    }
    MZ10_HomeCards(tiles,offset,gap,scale);
    if(mz10_scroll_frames>0)mz10_scroll_frames--;
    MZ7_FooterControls();
    MZ9_DrawViewFade(0);
}"""
s = once(s, "static void MZ7_DrawHome(MenuCtx *ctx)\n{", "static void MZ7_DrawHome(MenuCtx *ctx)\n{")
a,b=bounds(s,"MZ7_DrawHome")
s=s[:a]+home+s[b:]

library = r"""static void MZ5_DrawLibrary(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,focus=0,pos=ctx->games.posX+ctx->games.scrollX;
    MZ10_Lib L;
    memset(&L,0,sizeof(L));
    MZ7_Load();
    if(!mz7_view&&!mz6_nav_area){
        MZ7_DrawHome(ctx);
        return;
    }
    mz8_marquee=0;
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    L.cols=(mz7_columns==4)?4:3;
    L.per=L.cols*2;
    L.n=n;
    L.focus=focus;
    L.first=(focus/L.per)*L.per;
    L.heading=mz5_query[0]?mz5_query:"JOGOS INSTALADOS";
    L.nav_area=mz6_nav_area;
    L.nav_item=mz6_nav_item;
    L.filter=mz5_filter;
    MZ5_Frame("BIBLIOTECA");
    for(i=0;i<L.per&&i<8&&L.first+i<n;i++){
        int slot=i,idx=ids[L.first+i];
        char gameid[7]={0};
        MZ10_Tile *t=&L.tile[slot];
        t->on=true;
        t->name=ctx->games.gi[idx].Name;
        t->focused=(idx==pos);
        t->tex=MZ10_CachedCover(&ctx->games.gi[idx],slot);
        if(MZ_Id(&ctx->games.gi[idx],gameid))
            t->fav=MZ5_ListHas(mz5_favorites,mz5_favorites_n,gameid);
    }
    MZ10_LibraryScene(&L);
    MZ7_FooterControls();
    MZ9_DrawViewFade(1);
}"""
a,b=bounds(s,"MZ5_DrawLibrary")
s=s[:a]+library+s[b:]
# The loader's existing VSync loop redraws only while moving/fading/marquee.
# 20 smooth frames are available without busy sleeping or changing video mode.
s=once(s,
    "return (mz8_slide_frames>0||mz8_marquee!=0||MZ9_ViewAnimating());",
    "return (mz8_slide_frames>0||mz8_marquee!=0||"
    "MZ9_ViewAnimating()||mz10_scroll_frames>0);")
impl.write_text(s)
print("Aurora v1.0: cohesive Home/Library GX UI and 20-frame smoothstep carousel (60Hz VSync when enabled)")
