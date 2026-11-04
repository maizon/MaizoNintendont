#!/usr/bin/env python3
"""Verify actual MAIZO PS1 UI integration and native ABI is C-compatible.

This is a SOURCE/BUILD regression check. It cannot validate WiiSX PS1
emulation, save states, controls, GPU or playback on hardware.
"""
from pathlib import Path
import subprocess,tempfile,re

header=Path("src/maizo_ps1_backend_v1.h").read_text()
browser=Path("src/maizo_ps1_menu.inc").read_text()
p=Path("source/loader/include/maizo_v05_impl.h").read_text()
m=Path("source/loader/source/menu.c").read_text()
flow=Path(".github/workflows/maizo-build.yml").read_text()
doc=Path("docs/WIISX422_PS1_NATIVE_STATUS.md").read_text()
assert "MZPS1_NATIVE_ABI" in header
assert "MZPS1_GetNativeBackend" in header
assert "__attribute__((weak))" not in header
assert "MZPS1_GetNativeBackend" in header
assert "MZPS1_CheckCue(" in browser
assert "MZPS1_CheckPlaylist(" in browser
assert '!strcasecmp(e,".m3u")' in browser
assert "M3U: caminho de disco inseguro" in browser
assert "MZPS1_CheckImage(" in browser
assert "f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)" in browser
assert "MZPS1_Join(" in browser
assert '"usb:/wiisx/bios/SCPH1001.BIN"' in browser
assert '"usb:/ps1/bios/SCPH1001.BIN"' in browser
assert '"mzusb"' not in browser, "PS1 tab must use existing FatFs directly"
assert "MZ11_BootDol(" not in browser
assert "MZPS1_GetNativeBackend" in browser
assert "WiiSX nativo nao vinculado" in browser
assert "MZPS1_MAX_DEPTH" in browser
assert "MZPS1_MAX_INDEX" in browser
assert "MZPS1_Move(" in p
assert "MZPS1_Open(" in p
assert "MZPS1_Draw(" in p
assert "MZPS1_Back(" in p
assert "mz11_dashboard==2" in m
assert "mz11_dashboard=(mz11_dashboard+(right?1:2))%3;" in m
assert m.count("if(mz11_dashboard==2)")>=2
assert "MZ11_DrawMedia();" in m
assert "MZ5_DrawLibrary(ctx);" in m
assert "feat/wiisx422-native-ps1-integration" in flow
assert "python3 tools/link_wiisx422.py source" in flow
assert "DYNAREC=lightrec BUILTIN_GPU=unai HAVE_CHD=1" in flow
runtime=Path("src/maizo_ps1_libretro_runtime.inc").read_text()
for symbol in ("retro_init();","retro_load_game(&info)","retro_run();",
               "retro_unload_game();","retro_deinit();",
               "MZPS1_VideoRefresh","MZPS1_AudioBatch",
               "MZPS1_InputState","MZPS1_SaveCard",
               "MZMC_FatBridgeInstall(usb)","MZMC_FatBridgeUninstall(usb)"):
    assert symbol in runtime,symbol

assert "Beta_4.2.2" in doc
assert "322d8db0bcc9ae09f6b776b5930452360ea02863" in doc
assert "HARDWARE NOT VERIFIED" in doc
assert "COMPILADO E VINCULADO" in doc
# ABI header must remain directly usable by the eventual upstream C/C++ shim.
test=r'''
#include <assert.h>
#include <string.h>
#include "maizo_ps1_backend_v1.h"
static int boot(const char *image,const char *bios){
    assert(image && !strcmp(image,"usb:/ps1/sample.cue"));
    assert(bios==0);
    return 0;
}
static void stop(void){}
static const MZPS1_BackendV1 backend={
    MZPS1_NATIVE_ABI,sizeof(MZPS1_BackendV1),"WiiSX 4.2.2",boot,stop
};
const MZPS1_BackendV1 *MZPS1_GetNativeBackend(void){
    return &backend;
}
int main(void){
    const MZPS1_BackendV1 *b=MZPS1_GetNativeBackend();
    assert(b->abi==MZPS1_NATIVE_ABI);
    assert(b->struct_size==sizeof(MZPS1_BackendV1));
    assert(b->boot("usb:/ps1/sample.cue",0)==0);
    b->request_stop();
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    source=Path(tmp)/"abi.c"
    exe=Path(tmp)/"abi"
    source.write_text(test)
    subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",
                    "-Isrc",str(source),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
for symbol in ("MZPS1_SwapDisc","mzps1_discs.set_eject_state",
               "MZPS1_PrefsSave","MZPS1_PrefsLoad",
               "MZPS1_StateSave","MZPS1_StateLoad",
               "MZPS1_AudioBegin","MZPS1_VideoRefresh",
               "retro_set_controller_port_device(i,type)",
               "pcsx_rearmed_multitap","pcsx_rearmed_spu_interpolation",
               "mzps1_pads[4]"):
    assert symbol in runtime,symbol
assert "mzps1_prior_dma_callback" in runtime
assert "AUDIO_GetDSPSampleRate()" in runtime
assert "AUDIO_RegisterDMACallback(mzps1_prior_dma_callback)" in runtime
assert "RETRO_ENVIRONMENT_SET_DISK_CONTROL_INTERFACE" in runtime
assert "RETRO_DEVICE_ID_JOYPAD_L2" in runtime
assert "RETRO_DEVICE_ID_JOYPAD_R2" in runtime
assert "PAD_TRIGGER_Z|PAD_TRIGGER_L" in runtime
assert "PAD_TRIGGER_Z|PAD_TRIGGER_R" in runtime
assert "Caminho PS1 excede limite" in browser
assert "RETRO_ENVIRONMENT_GET_DISK_CONTROL_INTERFACE_VERSION" in runtime
assert "MZPS1_SwapDisc()" in runtime
assert "MZPS1_SettingsMenu" in p
assert "MZPS1_SettingsMenu" in m
assert "MZPS1_SettingsMenu" in Path("src/maizo_ps1_settings.inc").read_text()
assert "FPAD_X(0)" in m

print("PASS: 3-tab PS1 library, actual image/CUE preflight, native ABI C test")
print("EXPERIMENTAL: WiiSX core is compiled+linked in CI; HARDWARE NOT VERIFIED")
