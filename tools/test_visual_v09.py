#!/usr/bin/env python3
"""Structural tests for UI-only v0.9 after all real Nintendont patches apply."""
from pathlib import Path
import sys
if len(sys.argv)!=2:
    raise SystemExit("usage: test_visual_v09.py <source root>")
root=Path(sys.argv[1])/"loader"
s=(root/"include/maizo_v05_impl.h").read_text()
m=(root/"source/menu.c").read_text()
assert s.count("static void MZ9_DrawViewFade(int page)\n{")==1
assert s.count("static void MZ9_DrawMenuFade(int *frames)\n{")==1
assert s.count("static void MZ9_ScreenshotQuickView(const gameinfo *g)\n{")==1
assert s.count("MZ9_DrawViewFade(0);")==1
assert s.count("MZ9_DrawViewFade(1);")==1
assert s.count("MZ9_DrawMenuFade(&intro);")==2
assert s.count("if(FPAD_X(0))MZ9_ScreenshotQuickView(g);")==1
assert "MZ8_LoadGalleryArt(g,4)" in s
assert "if(tex)GRRLIB_FreeTexture(tex);" in s
assert "if(mz9_home_art_kind==4||mz9_home_art_kind==5||" in s
assert "mz9_home_art_kind=MZ8_ArtPrefType(id);" in s
assert "MZ8_ArtFolder(mz9_home_art_kind),id);" in s
assert "mz9_home_art_kind=2;" in s
assert "MZ9_ViewAnimating());" in s
assert "GRRLIB_DrawImg(0,63,mz8_home_banner,0," in s
assert "640.0f/mz8_home_banner->w" in s
assert "379.0f/mz8_home_banner->h" in s
assert "if(mz9_visible_page<0)" in s
assert "#define MZ9_FADE_FRAMES 8" in s
assert '"Modo CRT"' not in s[s.index("static void MZ5_QuickMenu("):]
# Confirm rendering remains inside the original loader's menu (no gameplay patch).
assert "if(ctx.menuMode==0 && MZ8_NeedsRedraw())ctx.redraw=true;" in m
print("PASS: v0.9 visual integration, resource cleanup, bounded artwork and menu entry")
