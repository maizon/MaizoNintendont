#!/usr/bin/env python3
"""Host-compile the EXACT production fade state machine with an instrumented GX sink."""
from pathlib import Path
import subprocess
import tempfile

visual=Path("src/maizo_v09_visual.inc").read_text()
a=visual.index("static unsigned int MZ9_FadeAlpha(")
b=visual.index("static void MZ9_ScreenshotQuickView(",a)
prod=visual[a:b]
assert "MZ9_DrawViewFade" in prod and "MZ9_DrawMenuFade" in prod
harness=r"""
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
typedef uint32_t u32;
#define MZ9_FADE_FRAMES 8
#define RGBA(r,g,b,a) (((u32)(r)<<24)|((u32)(g)<<16)|((u32)(b)<<8)|(u32)(a))
static int mz9_visible_page=-1;
static int mz9_view_fade=0;
static int draws=0;
static u32 last_color=0;
static void GRRLIB_Rectangle(int x,int y,int w,int h,u32 c,int filled)
{
    if(x!=0||y!=63||w!=640||h!=379||!filled){
        fprintf(stderr,"unexpected GX draw bounds\n");
        draws=-999;
    }else draws++;
    last_color=c;
}
""" + prod + r"""
#define CHECK(ok) do{if(!(ok)){fprintf(stderr,"assert failed: %s\n",#ok);return 1;}}while(0)
int main(void)
{
    int i,fade=8,old=draws;
    CHECK(MZ9_FadeAlpha(8)==160);
    CHECK(MZ9_FadeAlpha(100)==160);
    CHECK(MZ9_FadeAlpha(-1)==0);
    MZ9_DrawViewFade(0); /* first draw must not flash */
    CHECK(draws==old && !MZ9_ViewAnimating());
    MZ9_DrawViewFade(1);
    CHECK(draws==old+1 && (last_color&255u)==160u);
    for(i=0;i<7;i++)MZ9_DrawViewFade(1);
    CHECK(!MZ9_ViewAnimating());
    CHECK(draws==old+8);
    MZ9_DrawViewFade(1);
    CHECK(draws==old+8); /* static page must not animate continuously */
    MZ9_DrawViewFade(0);
    CHECK(draws==old+9 && MZ9_ViewAnimating());
    old=draws;
    for(i=0;i<8;i++)MZ9_DrawMenuFade(&fade);
    CHECK(fade==0 && draws==old+8);
    MZ9_DrawMenuFade(&fade);
    CHECK(draws==old+8); /* animation terminates */
    puts("PASS: production C fade state, frame cap, alpha and GX draw area");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/"fade.c"
    exe=Path(tmp)/"fade"
    src.write_text(harness)
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror",
                    str(src),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
