#!/usr/bin/env python3
"""Check actual generated sources; devkitPPC build validates PPC C/assembler."""
from pathlib import Path
ui=Path("source/loader/include/maizo_v05_impl.h").read_text()
video=Path("source/loader/source/grrlib.c").read_text()
main=Path("source/loader/source/menu.c").read_text()
launch=Path("source/loader/source/maizo_v11_launch.c").read_text()
asm=Path("source/loader/source/maizo_v11_trampoline.S").read_text()
for token in (
    "MZ11_BootDol(", "MZ11_ScanModules(", "MZ11_ModuleMenu(",
    "MZ11_LoadVideo(", "MZ11_VideoMenu(", "MZ11_ShowPhoto(",
    'MZ11_BootDol("sd:/apps/wiimc/boot.dol",filepath)',
    'MZ11_BootDol("usb:/apps/wiimc/boot.dol",filepath)',
):
    assert token in ui,token
assert "MZ11_LoadVideo();" in main
assert "int MZ11_SetLoaderVideo(int mode)" in video
for v in ("TVNtsc480Int","TVMpal480IntDf",
          "TVEurgb60Hz480Int","TVPal576IntDfScale"):
    assert v in video,v
for v in ("MZ11_GUARD_BASE","MZ11_PrepareDol","ARGV_MAGIC",
          "CloseDevices();","__exception_closeall();",
          "__IOS_LaunchNewIOS(58)"):
    assert v in launch,v
for v in ("MZ11_PpcTrampolineStart","MZ11_PpcTrampolineEnd",
          "icbi","dcbf","bctr"):
    assert v in asm,v
assert "MZ11_PpcTrampoline" in launch
assert ui.count("static void MZ11_VideoMenu(void)")==1
assert ui.count("static void MZ11_ModuleMenu(void)")==1
print("v1.1 Wii loader integration: video, WiiMC playback handoff and modules source checks passed")
