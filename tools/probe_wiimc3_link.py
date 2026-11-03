#!/usr/bin/env python3
"""Real, linked WiiMC-SSLC v3 MPlayer/FFmpeg symbols, NO executable chainloading.
This experimental test deliberately calls mplayer_main only for unreachable
internal debug category 99 until the player lifecycle is safe to enter.
"""
from pathlib import Path
import sys, shutil
base=Path(sys.argv[1])
mk=base/"loader/Makefile"
s=mk.read_text()
assert "LIBS\t:= -lfreetype" in s
s=s.replace("LIBS\t:= -lfreetype", "LIBS\t:= -lmplayerwii -lavformat -lavcodec -lswscale -lavutil -liconv -lfreetype",1)
anchor="\t\t\t\t\t-L$(LIBOGC_LIB)"
assert anchor in s
extras=["portlibs" ,"source/mplayer","source/mplayer/ffmpeg/libavcodec","source/mplayer/ffmpeg/libavformat","source/mplayer/ffmpeg/libavutil","source/mplayer/ffmpeg/libswscale"]
s=s.replace(anchor,anchor+" \\\n"+ " \\\n".join("\t\t\t\t\t-L$(CURDIR)/../wiimc3/"+(item if item!="portlibs" else "portlibs/lib") for item in extras),1)
mk.write_text(s)
for fn in ('mem2_manager.c','mem2_manager.h'):
    shutil.copyfile(base/'wiimc3/source/utils'/fn, base/'loader/source'/fn)
p=base/"loader/include/maizo_v05_impl.h"
s=p.read_text()
a="static void MZ12_RunSelectedMedia(int category)\n{"
assert s.count(a)==1
s=s.replace(a,"extern const char _ctype_[];\nchar *__ctype_ptr__=(char *)_ctype_;\nbool use32kHz=false;\nunsigned char useDumbRP=1;\nint sync_interlace=0;\nvoid SetLastDVDMotorTime(void){}\nvoid SetMplTiledOff(void){}\nvoid SetInterlaceOff(void){}\nbool CacheThreadSuspended(void){return true;}\nvoid ResumeCacheThread(void){}\nbool WakeupUSB(void){return true;}\nbool StartDVDMotor(void){return false;}\nvoid SetMPlayerSettings(void){}\nbool FindNextFile(bool load){(void)load;return false;}\nGXRModeObj *vmode=0;\nbool DisableVideoImg(void){return true;}\nvoid SetBufferingStatus(int state){(void)state;}\nbool need_wait=false;\nbool flip_pending=false;\nbool point_on=false;\nbool safe_gc=false;\nunsigned char whichfb=0;\nint DrawMPlayerGui(void){return 0;}\nvoid SetInterlace(void){}\nvoid SetMplTiled(void){}\nvoid TakeScreenshot(void){}\nvoid ShutdownGui(void){}\nint embedded_pic=0;\nint getMESS=0,getWeird=0,waitReload=0,cntReconnect=0;\nunsigned char *font_mem=NULL,*mono_mem=NULL;\nunsigned font_mem_size=0,mono_mem_size=0;\nint have_mono=0,subtitleFontFound=0,monospaced=0;\nvolatile int mzmc_progress_done=0,mzmc_progress_total=0;\nvoid ShowProgress(const char *msg,int done,int total)\n{(void)msg;mzmc_progress_done=done;mzmc_progress_total=total;}\nextern int mplayer_main(void);\n"+a+"\n    if(category==99)mplayer_main();\n",1)
sub=Path("src/maizo_wiimc3_subtitle_bridge.inc").read_text()
needle="extern int mplayer_main(void);"
assert s.count(needle)==1
s=s.replace(needle,sub+"\n"+needle,1)
# Link the ORIGINAL SSLC 3.0 font for the bundled libass renderer.
# Never embed a second executable; this assembler object is just TTF data.
font=base/"loader/source/mzmc_font.S"
font.write_text('''    .section .rodata
    .balign 32
    .global font_ttf
    .type font_ttf, @object
font_ttf:
    .incbin "/work/wiimc3/source/fonts/font.ttf"
    .size font_ttf, .-font_ttf
''')
p.write_text(s)
print("Experimental MPlayer symbols referenced and original WiiMC archives in loader link chain")
