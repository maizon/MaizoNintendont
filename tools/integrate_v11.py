#!/usr/bin/env python3
from pathlib import Path
import re,sys
root=Path(sys.argv[1])/"loader"
p=root/"include/maizo_v05_impl.h"
q=root/"source/menu.c"
ui=Path("src/maizo_v11_ui.inc").read_text()
def cut(s,name):
    m=re.search(r"(?m)^static\s+void\s+"+name+r"\s*\(",s)
    if not m:raise RuntimeError("missing "+name)
    start=m.start();brace=s.index("{",m.end());depth=0
    for i in range(brace,len(s)):
        if s[i]=="{":depth+=1
        if s[i]=="}":
            depth-=1
            if not depth:return start,i+1
    raise RuntimeError("unbalanced")
home=ui[slice(*cut(ui,"MZ7_DrawHome"))]
library=ui[slice(*cut(ui,"MZ5_DrawLibrary"))]
helpers=ui.replace(home,"",1).replace(library,"",1)
s=p.read_text()
anchor="static void MZ7_DrawHome(MenuCtx *ctx)\n{"
assert s.count(anchor)==1
s=s.replace(anchor,helpers+"\n"+anchor,1)
for name,value in (("MZ7_DrawHome",home),("MZ5_DrawLibrary",library)):
    a,b=cut(s,name);s=s[:a]+value.replace('{','{\n    if(mz11_dashboard){MZ11_DrawMedia();return;}',1)+s[b:]
s=s.replace("MZ9_ViewAnimating()||mz10_scroll_frames>0);","MZ9_ViewAnimating()||mz11_frames>0);",1)
p.write_text(s)
print("v11 GX UI applied")
