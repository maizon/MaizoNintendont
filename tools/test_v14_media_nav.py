#!/usr/bin/env python3
"""Regression: R/L must actually paint Media; Media B must never be swallowed.

Checks are applied to the generated Nintendont loader code, not just to a
template. DevkitPPC CI subsequently compiles this same generated source.
"""
from pathlib import Path
s=Path("source/loader/source/menu.c").read_text()
ui=Path("source/loader/include/maizo_v05_impl.h").read_text()
fpad=Path("source/loader/source/FPad.c").read_text()
pager=Path("src/maizo_v11_pager.inc").read_text()
k=s.index("static bool UpdateGameSelectMenu(MenuCtx *ctx)")
end=s.index("static const char *const *GetSettingsDescription",k)
game=s[k:end]
assert "mz11_dashboard=(mz11_dashboard+(right?1:2))%3;" in game
assert "if(mz11_dashboard==1){" in game
assert "MZ11_DrawMedia();" in game, "R branch must draw on this frame"
assert "else MZ5_DrawLibrary(ctx);" in game, "B root must draw games"
assert "if(changed||ctx->redraw){" in game
assert "mz11_media_depth=0;" in game
assert "mz11_media_path[0]=0;" in game
assert "if(mz11_dashboard)MZ11_DrawMedia();" in game
assert "if(FPAD_Cancel(0)){" in game, "B navigation inside Media"
assert "bool FPAD_MaizoL(void)" in fpad and "bool FPAD_MaizoR(void)" in fpad
assert "PAD_TRIGGER_R" in fpad and "PAD_TRIGGER_L" in fpad
assert "if( !mz11_dashboard && ctx.menuMode == 0 && FPAD_Cancel(0) )" in s
assert "if( !mz11_dashboard && ctx.menuMode != 0 && FPAD_Cancel(0) )" in s
assert "if( FPAD_Cancel(0) && ctx.menuMode == 0" not in s
assert 'const char *roots[]={GetRootDevice(),UseSD?"usb":"sd"};' in ui
assert "MZ11_DrawMedia(void)" in ui
assert "MZPS1_Draw(void)" in ui
assert "MZ12_RunSelectedMedia(mz11_media_category)" in ui
assert "MZ13_AviOpen(" not in ui, "legacy silent AVI preview must not be linked"
assert 'MZ11_MEDIA_TOTAL_MAX 8192' in ui
print("PASS: L/R cycles GameCube/Media/PS1; B navigation and root FAT scanning")
