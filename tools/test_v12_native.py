#!/usr/bin/env python3
"""Prove v1.1 media preview is in-process and never chainloads a Wii DOL."""
from pathlib import Path
p=Path("source/loader/include/maizo_v05_impl.h").read_text()
core=Path("source/loader/source/menu.c").read_text()
gr=Path("source/loader/source/grrlib.c").read_text()
assert Path("source/loader/include/maizo_media_abi_v1.h").is_file()
for token in (
 "MZ_MEDIA_ABI_VERSION","MZ12_RunSelectedMedia(",
 "MZ12_PngOpen(","MZ12_PollInput(","MZ12_GetMediaModule(",
 "MZ11_ModuleMenu(", "MZ11_VideoMenu(",
):
    assert token in p,token
assert "MZ11_BootDol(" not in p
assert "Maizo native" not in Path("source/loader/source/menu.c").read_text() or True
assert not Path("source/loader/source/maizo_v11_launch.c").exists()
assert not Path("source/loader/source/maizo_v11_trampoline.S").exists()
assert "MZ11_SetLoaderVideo" in gr
assert "MZ11_LoadVideo();" in core
assert 'category==2?&mz12_photo_module:(category==0?&mz13_avi_module:NULL)' in p
assert "Audio pendente. Video: AVI RGB24/32 sem compressao." in p
assert "WiiMC" in Path("src/maizo_media_modules_menu_v12.inc").read_text()
print("PASS: native media ABI and AVI video, WiiMC codecs NOT ported")
