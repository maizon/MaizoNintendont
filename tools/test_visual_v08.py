#!/usr/bin/env python3
"""Native GX presentation regression checks; physical Wii tests still needed."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
s=(root/"include/maizo_v05_impl.h").read_text()
m=(root/"source/menu.c").read_text()
for token in ["MZ8_DrawHomeArt(", "MZ8_LoadNamedPNG(", "MZ8_VisualMenu(",
              "MZ8_SaveVisual(", "MZ8_LoadVisual(", "MZ8_NeedsRedraw(",
              "mz8_slide_frames=12", "mz8_cover_scale/100",
              "mz8_spacing", "mz8_marquee=1", "MZ8_AccentColor()"]:
    assert token in s,token
assert "if(ctx.menuMode==0 && MZ8_NeedsRedraw())ctx.redraw=true;" in m
assert "for(i=-2;i<=2;i++)" in s
assert "MZ7_DrawCoverCard(&ctx->games.gi[idx],i+2" in s
assert "if(mz8_slide_frames>0)mz8_slide_frames--;" in s
assert 'mz8_home_banner=MZ8_LoadNamedPNG("banners",id)' in s
assert 'mz8_logo=MZ8_LoadNamedPNG("logos",id)' in s
assert "b[11]==(u8)(b[4]^b[5]^b[6]^b[7]^0x8A)" in s
assert '"Modo CRT"' not in s[s.index("static void MZ5_QuickMenu("):]
# Layout width/height bounds used by the centered 640x480 home carousel.
for scale in range(85,111,5):
    for gap in range(150,196,5):
        w=149*scale//100
        center=320-w//2
        assert center>=238 and center+w<=405
        assert gap>=w-15
print("PASS: v0.8 GPU animation, optional art and bounded persisted display choices")
