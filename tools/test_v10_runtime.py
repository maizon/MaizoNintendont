#!/usr/bin/env python3
"""Compile and exercise real v10 native-GX carousel interpolation on host."""
from pathlib import Path
import subprocess
import tempfile

s=Path("tools/integrate_v10_aurora.py").read_text()
a=s.index("static int MZ10_CubicOffset(")
b=s.index("\n}\n",a)+2
actual=s[a:b]
assert "Smoothstep" in actual
c=r'''
#include <stdio.h>
#define MZ10_SCROLL_FRAMES 20
'''+actual+r'''
#define CHECK(msg,cond) do {if(!(cond)){fprintf(stderr,"FAIL %s\n",msg);return 1;}}while(0)
int main(void){
    int last=-1000000,f;
    CHECK("start offset",MZ10_CubicOffset(20,1,168)==-168);
    CHECK("end offset",MZ10_CubicOffset(0,1,168)==0);
    CHECK("reverse",MZ10_CubicOffset(20,-1,168)==168);
    CHECK("clamp",MZ10_CubicOffset(42,1,168)==-168);
    CHECK("clamp tail",MZ10_CubicOffset(-3,1,168)==0);
    for(f=20;f>=0;f--){
        int off=MZ10_CubicOffset(f,1,168);
        CHECK("monotonic",off>=last);
        CHECK("bounded",off>=-168&&off<=0);
        last=off;
    }
    puts("PASS: compiled production 20-frame cubic GX scroll function");
    return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/"gxscroll.c"
    exe=Path(d)/"gxscroll"
    src.write_text(c)
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror",str(src),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
