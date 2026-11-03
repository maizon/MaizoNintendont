#!/usr/bin/env python3
"""Static + fixture tests for the real in-process AVI RGB24/32 GX video path."""
from pathlib import Path
import struct
s=Path("source/loader/include/maizo_v05_impl.h").read_text()
a=Path("src/maizo_avi_video_v13.inc").read_text()
assert s.count("static MZ_MediaResult MZ13_AviOpen(")==1
assert s.count("static const MZ_MediaModuleV1 mz13_avi_module")==1
assert 'category==0?&mz13_avi_module:NULL' in s
assert "GRRLIB_DrawImg((640.0f-dw)*0.5f" in s
assert "MZ13_NextFrame()" in s
assert "MZ12_PollInput(&input)" in s
assert "MZ13_ReadAt" in s and "f_lseek" in s
assert "MZ13_AVI_MAX_WIDTH 480" in s
assert "MZ13_AVI_MAX_HEIGHT 360" in s
assert "MZ13_Match(chunk,\"00db\")" in s and "MZ13_Match(chunk,\"00dc\")" in s
assert "GRRLIB_FlushTex(mz13_avi.tex)" in s
assert "MZ11_BootDol(" not in s
assert "#include <libav" not in a and "mplayer_main(" not in a
p=Path("dist/media/videos/maizo_avi_rgb_demo.avi")
b=p.read_bytes()
assert b[:4]==b"RIFF" and b[8:12]==b"AVI "
assert struct.unpack_from("<I",b,4)[0]==len(b)-8
assert b"LIST" in b and b"hdrl" in b and b"movi" in b
assert b"vidsDIB " in b and b"strf" in b and b"00db" in b
movi=b.index(b"movi")
assert movi>12
frame_idx=b.index(b"00db",movi)
frame_len=struct.unpack_from("<I",b,frame_idx+4)[0]
assert frame_len==((96*3+3)//4)*4*64
assert b[frame_idx+8:frame_idx+8+16] != b"\0"*16
print("PASS: native GX AVI video path, raw24 AVI test fixture, no DOL launch")
