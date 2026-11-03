#!/usr/bin/env python3
"""Integrate UI-only v0.9 improvements after v0.8 art/gallery integration.

No writes to Nintendont kernel, game PADReadGC, HID driver or resetstub.
Every replacement is scoped and checks an exact anchor count.
"""
from pathlib import Path
import sys
if len(sys.argv)!=2:
    raise SystemExit("usage: integrate_v09_visual.py <nintendont source root>")

impl=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=impl.read_text()
def one(text, old, new):
    n=text.count(old)
    if n!=1:
        raise RuntimeError(f"v0.9 expected one patch anchor, got {n}: {old[:95]!r}")
    return text.replace(old,new,1)

# All prototype variables must precede the existing Home renderer.
inject=(
    "#define MZ9_FADE_FRAMES 8\n"
    "static int mz9_home_art_kind=2;\n"
    "static void MZ9_DrawViewFade(int page);\n"
    "static int MZ9_ViewAnimating(void);\n"
    "static void MZ9_DrawMenuFade(int *frames);\n"
    "static void MZ9_ScreenshotQuickView(const gameinfo *g);\n"
)
s=one(s,"static u32 MZ8_AccentColor(void);",
    inject+"static u32 MZ8_AccentColor(void);")

# Fade animation is rendered on the same GX surface; no extra frame buffers.
a=s.index("static void MZ7_DrawHome(MenuCtx *ctx)\n{")
b=s.index("static void MZ5_DrawLibrary(MenuCtx *ctx)",a)
home=s[a:b]
home=one(home,"    MZ7_FooterControls();",
    "    MZ7_FooterControls();\n    MZ9_DrawViewFade(0);")
s=s[:a]+home+s[b:]
a=s.index("static void MZ5_DrawLibrary(MenuCtx *ctx)\n{")
b=s.index("static void MZ5_ScreenMessage(",a)
lib=s[a:b]
lib=one(lib,"    MZ7_FooterControls();",
    "    MZ7_FooterControls();\n    MZ9_DrawViewFade(1);")
s=s[:a]+lib+s[b:]

# The Nintendont UI should redraw only while fading or scrolling.
s=one(s,"return (mz8_slide_frames>0||mz8_marquee!=0);",
    "return (mz8_slide_frames>0||mz8_marquee!=0||MZ9_ViewAnimating());")

# Keep art-type metadata in memory, never re-open the preference file per frame.
a=s.index("static void MZ8_DrawHomeArt(const gameinfo *g)\n{")
b=s.index("static int MZ8_NeedsRedraw(void)",a)
art=s[a:b]
art=one(art,'        mz8_logo=MZ8_LoadNamedPNG("logos",id);',
    '        mz9_home_art_kind=MZ8_ArtPrefType(id);\n'
    '        mz8_logo=MZ8_LoadNamedPNG("logos",id);')
art=one(art,"MZ8_ArtFolder(MZ8_ArtPrefType(id)),id);",
    "MZ8_ArtFolder(mz9_home_art_kind),id);")
art=one(art,
    '        if(!mz8_home_banner)\n'
    '            mz8_home_banner=MZ8_LoadNamedPNG("banners",id);',
    '        if(!mz8_home_banner){\n'
    '            mz8_home_banner=MZ8_LoadNamedPNG("banners",id);\n'
    '            mz9_home_art_kind=2;\n'
    '        }')
art=one(art,
    '        GRRLIB_DrawImg(22,71,mz8_home_banner,0,\n'
    '           595.0f/mz8_home_banner->w,76.0f/mz8_home_banner->h,0xFFFFFF80);\n'
    '        GRRLIB_Rectangle(22,71,595,76,0x22252B80,true);',
    '''        if(mz9_home_art_kind==4||mz9_home_art_kind==5||
           mz9_home_art_kind==6){
            /* Backdrop stays below cards/text and the footer. */
            GRRLIB_DrawImg(0,63,mz8_home_banner,0,
                640.0f/mz8_home_banner->w,
                379.0f/mz8_home_banner->h,0xFFFFFF70);
            GRRLIB_Rectangle(0,63,640,379,0x161920C0,true);
        }else{
            GRRLIB_DrawImg(22,71,mz8_home_banner,0,
                595.0f/mz8_home_banner->w,
                76.0f/mz8_home_banner->h,0xFFFFFF80);
            GRRLIB_Rectangle(22,71,595,76,0x22252B80,true);
        }''')
s=s[:a]+art+s[b:]

# Add an X shortcut to fullscreen preview of local screenshots in game details.
a=s.index("static bool MZ5_Details(const gameinfo *g)\n{")
end_marker="    return false;\n}\n"
b=s.index(end_marker,a)+len(end_marker)
details=s[a:b]
details=one(details,"    int focus=0;",
    "    int focus=0;\n    int intro=MZ9_FADE_FRAMES;")
details=one(details,
    'MZ5_RenderFooter("A Selecionar  B Voltar  ESQ/DIR Navegar");',
    'MZ5_RenderFooter("A Escolher  B Voltar  X Screenshot  ESQ/DIR");')
details=one(details,
    '        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();',
    '        MZ9_DrawMenuFade(&intro);\n'
    '        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();')
details=one(details,
    '        if(FPAD_Cancel(0)||FPAD_Start(0))break;',
    '        if(FPAD_Cancel(0)||FPAD_Start(0))break;\n'
    '        if(FPAD_X(0))MZ9_ScreenshotQuickView(g);')
s=s[:a]+details+s[b:]

# Fade the top-level options panel in rather than jumping visually.
a=s.index("static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)\n{")
b=s.index("/* Restore the selected original device view",a)
menu=s[a:b]
menu=one(menu,"    int group=0,focus=0,area=0,i;",
    "    int group=0,focus=0,area=0,i;\n"
    "    int intro=MZ9_FADE_FRAMES;")
menu=one(menu,
    '        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();',
    '        MZ9_DrawMenuFade(&intro);\n'
    '        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();')
s=s[:a]+menu+s[b:]

# Insert functions after art helper definitions, before QuickMenu.
source=Path("src/maizo_v09_visual.inc").read_text()
variable="static int mz9_home_art_kind=2;"
if source.count(variable)!=1:
    raise RuntimeError("v0.9 art state missing")
source=source.replace(variable,"",1)
source=source.replace("#define MZ9_FADE_FRAMES 8","",1)
s=one(s,
    "static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)",
    source+"\nstatic void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)")
impl.write_text(s)
print("Maizo v0.9: GX page/menu fade, per-game dynamic backdrop and screenshot quick view")
