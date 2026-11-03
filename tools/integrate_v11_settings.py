#!/usr/bin/env python3
"""Replace nested config categories with a single scrollable settings page.
B on Games opens this page, B in Media retains folder-back behavior.
"""
from pathlib import Path
import re,sys
root=Path(sys.argv[1])/"loader"
p=root/"include/maizo_v05_impl.h"
q=root/"source/menu.c"
s=p.read_text()
menu=Path("src/maizo_v11_settings.inc").read_text()
menu=menu.replace("static void MZ11_UnifiedSettings(",
                  "static void MZ5_QuickMenu(",1)
m=re.search(r"(?m)^static void MZ5_QuickMenu\s*\(",s)
assert m
a=m.start();o=s.index("{",m.end());d=0
for j in range(o,len(s)):
    if s[j]=="{":d+=1
    if s[j]=="}":
        d-=1
        if not d:break
else:raise RuntimeError("unbalanced settings function")
s=s[:a]+menu+s[j+1:]
p.write_text(s)
s=q.read_text()
# Main Nintendont loop used B to switch to legacy settings; use unified page.
old="if( FPAD_Cancel(0) )"
assert s.count(old)==1,s.count(old)
s=s.replace(old,
"""if( !mz11_dashboard && ctx.menuMode == 0 && FPAD_Cancel(0) )
        {
            MZ5_QuickMenu(gi,gamecount,
                ctx.games.posX+ctx.games.scrollX);
            ctx.redraw=true;
            continue;
        }
        /* Check dashboard BEFORE calling FPAD_Cancel: FPAD_Cancel consumes
           the B button by setting SLock, even if the rest of && is false.
           The old order swallowed B in the Media browser. */
        if( !mz11_dashboard && ctx.menuMode != 0 && FPAD_Cancel(0) )""",1)
# Keep old advanced settings reachable through explicit unified menu entry.
q.write_text(s)
print("Unified settings: B from Games, all options on one scrolling page")
