#!/usr/bin/env python3
"""Non-invasive Nintendont GC video profile menu integration.

Modifies generated loader header ONLY. Keeps Nintendont kernel untouched,
uses upstream VideoScale and VideoOffset NIN_CFG fields at game launch.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1]) / "loader"
target = root / "include/maizo_v05_impl.h"
s = target.read_text()
anchor = "static void MZ5_GamePrefsMenu(const gameinfo *g)\n{"
assert s.count(anchor) == 1
assert "MZGC_ApplyGameVideo" not in s
s = s.replace(
    anchor,
    Path("src/maizo_gcvideo_v15.inc").read_text() + "\n" + anchor,
    1,
)
a = s.index(anchor)
b = s.index("static void MZ5_ApplyTriState(", a)
section = s[a:b]
old = 'MZ5_RenderFooter("B Salvar/voltar    X Restaurar preferencias globais");'
assert section.count(old) == 1
section = section.replace(
    old,
    'MZ5_RenderFooter("Y VIDEO DO JOGO   B Salvar   X Restaurar");',
)
old = 'if(FPAD_Down(0))focus=(focus+1)%8;'
assert section.count(old) == 1
section = section.replace(
    old,
    "if(FPAD_Y(0)){MZGC_GameVideoMenu(g);continue;}\n        " + old,
)
s = s[:a] + section + s[b:]
a = s.index("void MZ5_ApplyGamePreferences(void)")
b = s.index("static void MZ5_OnSelectedGame(", a)
section = s[a:b]
old = 'memset(&g,0,sizeof(g));memcpy(g.ID,mz5_selected_id,6);'
assert section.count(old) == 1
section = section.replace(
    old,
    old + "\n    MZGC_ApplyGameVideo(&g);\n"
          "    /* A geometry-only profile works even if the legacy prefs file is absent. */\n"
          "    DCFlushRange((void*)ncfg,sizeof(NIN_CFG));",
)
s = s[:a] + section + s[b:]
target.write_text(s)
print("MAIZO v15: per-title native GC VI width/X profiles and TV presets integrated")
