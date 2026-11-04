#!/usr/bin/env python3
"""Native host regression of the actual C carousel interpolator and patched Wii UI."""
from pathlib import Path
import re,subprocess,tempfile
src=Path("src/maizo_v11_ui.inc").read_text()
def definition(name):
    m=re.search(r"(?m)^static int "+name+r"\s*\(",src)
    assert m,name
    start=m.start();open_brace=src.index("{",m.end());level=0
    for i in range(open_brace,len(src)):
        if src[i]=="{":level+=1
        if src[i]=="}":
            level-=1
            if level==0:return src[start:i+1]
    raise AssertionError(name)
smooth=definition("MZ11_Smooth")
animate=definition("MZ11_AnimatePosition")
test=r"""
#include <assert.h>
#define MZ11_FRAMES 18
static int mz11_carousel=-1,mz11_from=0,mz11_target=0,mz11_frames=0;
"""+smooth+"\n"+animate+r"""
int main(void)
{
    int i,prev,current;
    assert(MZ11_Smooth(0)==0);
    assert(MZ11_Smooth(MZ11_FRAMES)==1000);
    prev=0;
    for(i=0;i<=MZ11_FRAMES;i++){
        current=MZ11_Smooth(i);
        assert(current>=prev && current<=1000);
        prev=current;
    }
    assert(MZ11_AnimatePosition(0)==0);
    prev=0;
    for(i=0;i<7;i++){
        current=MZ11_AnimatePosition(1000);
        assert(current>=prev&&current<=1000);
        assert(current-prev<100);
        prev=current;
    }
    for(i=0;i<25;i++){
        current=MZ11_AnimatePosition(0);
        assert(current>=0&&current<=prev);
        assert(prev-current<100);
        prev=current;
    }
    assert(current==0);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/"test.c"; exe=Path(d)/"test"
    path.write_text(test)
    subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror",
                    str(path),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
patched=Path("source/loader/include/maizo_v05_impl.h").read_text()
menu=Path("source/loader/source/menu.c").read_text()
fpad=Path("source/loader/source/FPad.c").read_text()
for feature in ("MZ11_DrawMedia","MZ11_LoadFanart","MZ11_Cards",
                "MZ11_MediaScan","mz11_frames>0"):
    assert feature in patched,feature
assert "FPAD_MaizoL" in fpad and "FPAD_MaizoR" in fpad
assert "MZ11_MediaOpen" in menu and "mz11_dashboard=(mz11_dashboard+(right?1:2))%3" in menu
assert "mz6_nav_area=1;ctx->redraw=true;" not in menu
print("v11 carousel retarget, GX, OPL rail and FPAD Media routing regression passed")
