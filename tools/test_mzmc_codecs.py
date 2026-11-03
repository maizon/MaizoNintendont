#!/usr/bin/env python3
"""Verify WiiMC-SSLC 3.0 ORIGINAL codec archives are present and built.

This proves codec presence in the supplied library archives, NOT real Wii
performance, display output, audio DMA or video playback on physical hardware.
"""
from pathlib import Path
import subprocess, sys
tree=Path(sys.argv[1]) if len(sys.argv)>1 else Path("source/wiimc3")
cfg=(tree/"source/mplayer/config.h").read_text()
required=(
    "CONFIG_H264_DECODER", "CONFIG_AAC_DECODER", "CONFIG_MP3_DECODER",
    "CONFIG_FLAC_DECODER", "CONFIG_VORBIS_DECODER", "CONFIG_MPEG4_DECODER",
    "CONFIG_MOV_DEMUXER", "CONFIG_AVI_DEMUXER", "CONFIG_OGG_DEMUXER",
    "CONFIG_MP3_DEMUXER",
)
for item in required:
    assert "#define "+item+" 1" in cfg, "WiiMC codec disabled: "+item

archives={
    "avcodec": tree/"source/mplayer/ffmpeg/libavcodec/libavcodec.a",
    "avformat":tree/"source/mplayer/ffmpeg/libavformat/libavformat.a",
    "mplayer":tree/"source/mplayer/libmplayerwii.a",
}
for name,path in archives.items():
    assert path.is_file() and path.stat().st_size>0, "Archive missing: "+str(path)
nm="/opt/devkitpro/devkitPPC/bin/powerpc-eabi-nm"
symbols={}
for name in ("avcodec","avformat"):
    text=subprocess.run([nm,"--defined-only",str(archives[name])],
        check=True,text=True,stdout=subprocess.PIPE).stdout
    symbols[name]=text
for name in ("ff_h264_decoder","ff_aac_decoder","ff_mp3_decoder",
             "ff_flac_decoder","ff_vorbis_decoder"):
    assert name in symbols["avcodec"], "Missing compiled FFmpeg decoder "+name
for name in ("ff_mov_demuxer","ff_avi_demuxer","ff_ogg_demuxer"):
    assert name in symbols["avformat"], "Missing compiled FFmpeg demuxer "+name
print("PASS: original WiiMC-SSLC 3.0 archives include H264/AAC/MP3/FLAC/Vorbis and MOV/AVI/OGG")
print("IMPORTANT: no playback or console output has been tested")
