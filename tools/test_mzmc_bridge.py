#!/usr/bin/env python3
"""Static protocol checks, not proof of physical Wii playback."""
from pathlib import Path
import re

bridge=Path("src/maizo_wiimc3_fatfs_bridge.c").read_text()
runtime=Path("src/maizo_wiimc3_runtime.inc").read_text()
abi=Path("src/maizo_media_abi_v1.h").read_text()
probe=Path("tools/probe_wiimc3_link.py").read_text()
ui=Path("src/maizo_v11_settings.inc").read_text()
width=Path("src/maizo_v11_video_menu.inc").read_text()
backend=Path("src/maizo_v11_video_backend.inc").read_text()
host=Path("src/maizo_wiimc3_host.inc").read_text()
advanced=Path("src/maizo_wiimc3_settings_menu.inc").read_text()
v12=Path("tools/integrate_v12_native.py").read_text()
flow=Path(".github/workflows/maizo-build.yml").read_text()

for token in (
    "devoptab_t", "AddDevice(", "RemoveDevice(", "f_open_char(",
    "f_read(", "f_lseek(", "f_size(", "f_close(",
    "MZMC_SeekR", "MZMC_FstatR", "MZMC_ReadR", "MZMC_StatR",
    "MZMC_FatBridgeInstall", "MZMC_FatBridgeUninstall",
    "LWP_MutexLock(", "LWP_MutexUnlock(", "EROFS", "EOVERFLOW",
    '"mzusb"', '"mzsd"', '"usb"', '"sd"',
):
    assert token in bridge,token
body=re.sub(r"/\\*.*?\\*/|//[^\\n]*","",bridge,flags=re.S)
assert "fatMountSimple(" not in body
assert "disk_initialize(" not in body
assert "fatUnmount(" not in body
for callback in ("MZMC_CloseR","MZMC_ReadR","MZMC_SeekR",
                 "MZMC_FstatR","MZMC_WriteR"):
    assert callback+"(struct _reent *r,void *fd" in bridge,callback
assert "target>INT32_MAX" not in bridge
assert "sizeof(FSIZE_t)<=4" in bridge
assert "mzmc_exit_requested" in bridge
assert "r->_errno=EINTR" in bridge
assert "mzmc_exit_requested=0;" in runtime
assert "MZMC_FatBridgeInstall(usb)" in runtime
assert "MZMC_FatBridgeUninstall(mzmc_bridge_device)" in runtime
assert "MZMC_GXTexturesReady()" in runtime
assert "MZMC_AudioReady()" in runtime
assert "MZMC_LoadPlaybackPrefs()" in runtime
assert "mzmc_mplayer_failure==1" in runtime
assert "mzmc_mplayer_failure==2" in runtime
assert "mzmc_mplayer_failure" in probe
assert "MZMC_AudioReady" in probe
assert "MZMC_GXTexturesReady" in probe
assert "osdep/gx_supp.o" in flow
assert "void SetMPlayerSettings(void){}" not in host
assert "wiiSetCacheFill(mzmc_cache_fill)" in host
assert "MZMC_SavePlaybackPrefs(void)" in host
assert "MZMC_SettingsMenu(void)" in advanced
assert "src/maizo_wiimc3_settings_menu.inc" in v12
assert "if(focus==22)MZMC_SettingsMenu();" in ui
assert 'check=fopen(bridge_path,"rb")' in runtime
assert "wiiLoadFile(bridge_path,NULL);" in runtime
assert "mzmc_last_os_errno=errno;" in runtime
assert "src/maizo_wiimc3_fatfs_bridge.c" in probe
assert "src/maizo_wiimc3_libfat_mount.c" not in probe
for result in ("MZ_MEDIA_BRIDGE_FAILED","MZ_MEDIA_FILE_FAILED",
               "MZ_MEDIA_PLAYER_EXITED","MZ_MEDIA_PLAYER_TIMEOUT"):
    assert result in abi,result
assert "FPAD_Right(0)" in ui and "FPAD_Left(0)" in ui
assert "if(focus==21)MZ11_ModuleMenu();" in ui
assert "Largura VI:" in width and "MZ11_SaveVideo();" in width
assert "custom.viWidth=mz11_vi_width;" in backend
assert "mz11_vi_width<640 || mz11_vi_width>720" in backend
assert "data[6]==1)mz11_vi_width=704" in width
assert "data[6]==2)mz11_vi_width=720" in width
print("PASS: FatFs/newlib device protocol and shutdown invariants; hardware NOT tested")

assert "MZ13_AviOpen(" not in Path("source/loader/include/maizo_v05_impl.h").read_text()
