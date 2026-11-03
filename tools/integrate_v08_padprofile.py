#!/usr/bin/env python3
"""Maizo icon profiles: automatic manufacturer suggestions + per-VID/PID prefs.

Uses ONLY the observed VID/PID from Nintendont. This changes visual prompts
and never remaps a physical controller or claims new XInput/USB driver support.
"""
from pathlib import Path
import sys
if len(sys.argv)!=2:raise SystemExit("usage: integrate_v08_padprofile.py <source root>")
impl=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=impl.read_text()
def once(s,old,new):
    count=s.count(old)
    if count!=1:raise RuntimeError("padprofile anchor count %d: %s"%(count,old[:90]))
    return s.replace(old,new,1)
s=once(s,"static void MZ8_PromptIcon", "static void MZ8_PromptIcon") if False else s
s=once(s,"static GRRLIB_texImg *mz8_prompt_textures[5][4];",
       "static int mz8_prompt_text_mode=0;\n"
       "static GRRLIB_texImg *mz8_prompt_textures[5][4];")
s=once(s,
    "if(profile<0||profile>4 || action<0||action>=4)return 0;",
    "if(mz8_prompt_text_mode||profile<0||profile>4 || action<0||action>=4)return 0;")
s=once(s,"static void MZ5_Frame(const char *page)",
       "static void MZ8_LoadPadProfile(void);\n"
       "static void MZ5_Frame(const char *page)")
s=once(s,"    MZ8_LoadVisual();\n    if(mz8_theme==0)",
       "    MZ8_LoadVisual();\n    MZ8_LoadPadProfile();\n    if(mz8_theme==0)")
inc=Path("src/maizo_padprofile_v08.inc").read_text()
s=once(s,"static void MZ7_ProfileMenu(void)",
       inc+"\nstatic void MZ7_ProfileMenu(void)")
# Keep the per-profile preview entirely separate from physical GC input.
start=s.index("static void MZ7_ProfileMenu(void)")
end=s.index("static void MZ7_ViewMenu(void)",start)
block=s[start:end]
block=once(block,
    "        MZ5_RenderFooter(\"A Selecionar   B Voltar   D-PAD Navegar\");",
    "        MZ8_ProfilePreview(focus);\n"
    "        MZ5_RenderFooter(\"A Escolher   X Icones/Letras   B Voltar\");")
block=once(block,
    "        if(FPAD_OK(0)){\n            mz7_pad=focus;MZ7_Save();break;",
    "        if(FPAD_X(0)){\n"
    "            mz8_prompt_text_mode^=1;\n"
    "            MZ8_SavePadProfile();\n"
    "        }\n"
    "        if(FPAD_OK(0)){\n"
    "            mz7_pad=focus;MZ7_Save();MZ8_SavePadProfile();break;")
s=s[:start]+block+s[end:]
impl.write_text(s)
print("Maizo: visual button prompts now preview and persist per VID/PID")
