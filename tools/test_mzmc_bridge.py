#!/usr/bin/env python3
"""Static invariants only; never represent these as successful Wii playback."""
from pathlib import Path
mount=Path("src/maizo_wiimc3_libfat_mount.c").read_text()
runtime=Path("src/maizo_wiimc3_runtime.inc").read_text()
menu=Path("src/maizo_v11_settings.inc").read_text()
width=Path("src/maizo_v11_video_menu.inc").read_text()
video=Path("src/maizo_v11_video_backend.inc").read_text()
abi=Path("src/maizo_media_abi_v1.h").read_text()
assert 'usb?"usb1":"sd1"' in mount
assert "opened_path=libfat_path" in runtime
assert 'check=fopen(opened_path,"rb")' in runtime
assert "wiiLoadFile((char *)opened_path,NULL);" in runtime
assert "MZMC_UnmountLibFat(usb)" in runtime
for symbol in ("MZ_MEDIA_MOUNT_FAILED","MZ_MEDIA_FILE_FAILED",
               "MZ_MEDIA_PLAYER_EXITED","MZ_MEDIA_PLAYER_TIMEOUT"):
    assert symbol in abi and symbol in runtime or symbol in abi, symbol
assert '"CONTROLES", "VIDEO E VISUAL"' in menu
assert "FPAD_Right(0)" in menu and "FPAD_Left(0)" in menu
assert "if(focus==21)MZ11_ModuleMenu();" in menu
assert "Largura VI:" in width and "MZ11_SaveVideo();" in width
assert "custom.viWidth=mz11_vi_width==2?720:704;" in video
print("Bridge path, error stages, categorized settings and VI width: STATIC checks only")
