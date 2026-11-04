#!/usr/bin/env python3
"""Real, linked WiiMC-SSLC v3 MPlayer/FFmpeg symbols, NO executable chainloading.
The production path uses the original MPlayer worker rather than the AVI prototype.
"""
from pathlib import Path
import sys, shutil
base=Path(sys.argv[1])
mk=base/"loader/Makefile"
s=mk.read_text()
assert "LIBS\t:= -lfreetype" in s
s=s.replace("LIBS\t:= -lfreetype", "LIBS\t:= -lmplayerwii -lavformat -lavcodec -lswscale -lavutil -liconv -lfat -lfreetype",1)
anchor="\t\t\t\t\t-L$(LIBOGC_LIB)"
assert anchor in s
extras=["portlibs" ,"source/mplayer","source/mplayer/ffmpeg/libavcodec","source/mplayer/ffmpeg/libavformat","source/mplayer/ffmpeg/libavutil","source/mplayer/ffmpeg/libswscale"]
s=s.replace(anchor,anchor+" \\\n"+ " \\\n".join("\t\t\t\t\t-L$(CURDIR)/../wiimc3/"+(item if item!="portlibs" else "portlibs/lib") for item in extras),1)
mk.write_text(s)
for fn in ('mem2_manager.c','mem2_manager.h'):
    shutil.copyfile(base/'wiimc3/source/utils'/fn, base/'loader/source'/fn)
# Compiler-probed original WiiMC core, backed by MAIZO GX and HID.
shutil.copyfile(base/'wiimc3/source/utils/mem2_manager.h',
                base/'loader/include/mem2_manager.h')
shutil.copyfile('src/maizo_wiimc3_fatfs_bridge.c',
                base/'loader/source/mzmc_fatbridge.c')

p=base/"loader/include/maizo_v05_impl.h"
s=p.read_text()
anchor="static const MZ_MediaModuleV1 *MZ12_GetMediaModule(int category)"
assert s.count(anchor)==1
host=Path("src/maizo_wiimc3_host.inc").read_text()
subtitle=Path("src/maizo_wiimc3_subtitle_bridge.inc").read_text()
runtime=Path("src/maizo_wiimc3_runtime.inc").read_text()
s=s.replace(anchor,host+"\n"+subtitle+"\n"+runtime+"\n"+anchor,1)
old="return category==2?&mz12_photo_module:NULL;"
assert s.count(old)==1,(old,s.count(old))
s=s.replace(old,
    "return category==2?&mz12_photo_module:"
    "((category==0||category==1)?&mzmc_wiimc3_module:NULL);",1)
p.write_text(s)

# WiiMC v3 was compiled using older devkitPPC/GCC with -mpaired.
# GCC 11 in the current historical CI image has removed this flag.
# Preserve original MPlayer source, CPP definitions and other target flags.
flags=base/"wiimc3/source/mplayer/config.mak"
cfg=flags.read_text()
assert "-mpaired" in cfg
cfg=cfg.replace("-mpaired", "").replace("-mstring", "")
# Legacy WiiMC config.h uses common tentative globals in several C objects.
# GCC 10+ switched -fno-common default: restore the upstream -fcommon ABI.
cfg=cfg.replace("-ffast-math","-ffast-math -fcommon")
flags.write_text(cfg)

# Rebuild only the original MPlayer main object so its thread can exit
# when the owner MAIZO GUI requests shutdown. Avoid orphan PPC workers
# before loading Nintendont GameCube kernel into MEM2.
mp=base/"wiimc3/source/mplayer/mplayer.c"
core=mp.read_text()
tag='#include "config.h"'
assert core.count(tag)==1
core=core.replace(tag,tag+"\n#ifndef MAXPATHLEN\n#define MAXPATHLEN 1024\n#endif\n#ifdef GEKKO\n"
    "volatile int mzmc_exit_requested=0;\n"
    "volatile int mzmc_at_idle=0;\n"
    "volatile int mzmc_mplayer_failure=0;\n#endif\n",1)
idle="do \n{\n  usleep(50000);"
assert core.count(idle)==1,core.count(idle)
core=core.replace(idle,"do \n{\n  mzmc_at_idle=1;\n  usleep(50000);",1)
end="}while (!filename);"
assert core.count(end)==1,core.count(end)
core=core.replace(end,
  "  if(mzmc_exit_requested && !filename){\n"
  "    controlledbygui=1;\n"
  "    return 0;\n"
  "  }\n"+end,1)
# During shutdown the cooperative cache worker can exit without ever
# reaching LWP_SuspendThread. Do not wait forever for a terminated worker.
# Normal playback retains the original suspend/wait ordering.
wait_suspended="while(!CacheThreadSuspended())"
assert core.count(wait_suspended)==1,core.count(wait_suspended)
core=core.replace(wait_suspended,
    "while(!mzmc_exit_requested && !CacheThreadSuspended())",1)
# Expose actual stream/demuxer startup errors from original upstream core.
stream_failure="if (!mpctx->stream) { // error..."
assert core.count(stream_failure)==1,core.count(stream_failure)
core=core.replace(stream_failure,
    "if (!mpctx->stream) { // error...\n"
    "        mzmc_mplayer_failure=1;",1)
demux_failure="if (!mpctx->demuxer)\n        goto goto_next_file;"
assert core.count(demux_failure)==1,core.count(demux_failure)
core=core.replace(demux_failure,
    "if (!mpctx->demuxer) {\n"
    "        mzmc_mplayer_failure=2;\n"
    "        goto goto_next_file;\n"
    "    }",1)
# Original audio readiness is only true after a decoder creates sh_audio.
core += '\n#ifdef GEKKO\nbool MZMC_AudioReady(void);\nbool MZMC_AudioReady(void) { return mpctx && mpctx->sh_audio != NULL; }\n#endif\n'
# Correct original upstream command queue races: configure the AF_SWITCH
# arguments BEFORE another worker can dequeue/free the command.
for name in ("volnorm=1:0.25","volnorm=2:0.25"):
    old='mp_input_queue_cmd(cmd);\n\tcmd->args[0].v.s = strdup("'+name+'");'
    assert core.count(old)==1,(name,core.count(old))
    core=core.replace(old,
        'cmd->args[0].v.s = strdup("'+name+'");\n\tmp_input_queue_cmd(cmd);',1)
# In the Wii U output branch the same race exists for volume filters.
vol_old='cmd->name=strdup("af_switch");\n\tmp_input_queue_cmd(cmd);\n\tchar wiiu[16];'
assert core.count(vol_old)==1
core=core.replace(vol_old,
    'cmd->name=strdup("af_switch");\n\tchar wiiu[16];',1)
vol_end='cmd->args[0].v.s = strdup(wiiu);'
assert core.count(vol_end)==1
core=core.replace(vol_end,vol_end+'\n\tmp_input_queue_cmd(cmd);',1)

mp.write_text(core)

# MAIZO hardware: WiiMC cache2 uses raw MEM2 0x90002000, colliding
# with Nintendont; network retry counter forces EOF after 80 reads.
cachefile=base/"wiimc3/source/mplayer/stream/cache2.c"
cachetxt=cachefile.read_text()
needle='#include "cache2.h"'
assert cachetxt.count(needle)==1
cachetxt=cachetxt.replace(needle,needle+
    '\n#include "../../utils/mem2_manager.h"\n'
    'extern volatile int mzmc_exit_requested;',1)
old='  if(global_buffer==NULL) global_buffer=0x90002000;\n  s->buffer=global_buffer;'
assert cachetxt.count(old)==1,('hard-coded cache',cachetxt.count(old))
cachetxt=cachetxt.replace(old,
    '  if(global_buffer==NULL)\n'
    '    global_buffer=mem2_malloc(s->buffer_size,MEM2_OTHER);\n'
    '  s->buffer=global_buffer;',1)
old='  c->buffer=NULL;\n  free(s->cache_data);'
assert cachetxt.count(old)==1,('cache free',cachetxt.count(old))
cachetxt=cachetxt.replace(old,
    '  if(global_buffer) {\n'
    '    mem2_free(global_buffer,MEM2_OTHER);\n'
    '    global_buffer=NULL;\n'
    '  }\n'
    '  c->buffer=NULL;\n  free(s->cache_data);',1)
start=cachetxt.index('if(getMESS != 0) { //this loop is significant')
end=cachetxt.index('++getWeird;',start)+len('++getWeird;')
cachetxt=cachetxt[:start]+(
    '/* Local playback: do not fake EOF after 80 cache reads. */\n'
    'if(mzmc_exit_requested) return 0;'
)+cachetxt[end:]
cachefile.write_text(cachetxt)
mp=base/"wiimc3/source/mplayer/mplayer.c"
core=mp.read_text()
old='int stream_cache_size=8*1024; // 8MB cache'
assert core.count(old)==1
core=core.replace(old,'int stream_cache_size=1024; // MAIZO bounded 1MB cache',1)
mp.write_text(core)

# The original GX decoder allocates four YUV textures but has no failure
# check; a NULL texture would crash when the first frame is displayed.
gx=base/"wiimc3/source/mplayer/osdep/gx_supp.c"
gx_src=gx.read_text()
gx_alloc="void GX_AllocTextureMemory()\n{"
assert gx_src.count(gx_alloc)==1
gx_close=gx_src.index("\n}\n",gx_src.index(gx_alloc))+3
gx_src=gx_src[:gx_close]+"\n"+(
    "int MZMC_GXTexturesReady(void);\n"
    "int MZMC_GXTexturesReady(void)\n{\n"
    "    return Yltexture && Yrtexture && Utexture && Vtexture;\n"
    "}\n"
)+gx_src[gx_close:]
gx.write_text(gx_src)


# Cooperatively stop WiiMC's original cache worker before joining it.
cachefile=base/"wiimc3/source/mplayer/stream/cache2.c"
cachetxt=cachefile.read_text()
# Newlib in the current devkitPPC no longer provides MAXPATHLEN.
cachetxt="#ifndef MAXPATHLEN\n#define MAXPATHLEN 1024\n#endif\n"+cachetxt
worker="void *mplayercachethread(void *arg)\n{"
assert cachetxt.count(worker)==1
cachetxt=cachetxt.replace(worker,
    "extern volatile int mzmc_exit_requested;\n"+worker,1)
workerstart="\twhile(1)\n\t{\n\t\tSuspendCacheThread();" 
assert cachetxt.count(workerstart)==1
cachetxt=cachetxt.replace(workerstart,
    "\twhile(!mzmc_exit_requested)\n\t{\n\t\tSuspendCacheThread();\n\t\tif(mzmc_exit_requested)break;",1)
cachefile.write_text(cachetxt)
# Use the upstream SSLC font's exact original bytes.
font=base/"loader/source/mzmc_font.S"
font.write_text('''    .section .rodata
    .balign 32
    .global font_ttf
    .type font_ttf, @object
font_ttf:
    .incbin "/work/wiimc3/source/fonts/font.ttf"
    .size font_ttf, .-font_ttf
''')
print("Native SSLC MPlayer/FFmpeg port configured: GX/AI, HID, FAT mounts, worker cleanup; no DOL handoff")
