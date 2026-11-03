#!/usr/bin/env python3
"""Post-integration regression checks for paginated FAT browser and PNG viewer."""
from pathlib import Path
s=Path("source/loader/include/maizo_v05_impl.h").read_text()
ui=Path("src/maizo_v11_photo.inc").read_text()
checks=(
 "MZ11_MEDIA_TOTAL_MAX 8192",
 "mz11_media_page*MZ11_MEDIA_MAX",
 "MZ11_MediaMove(int direction)",
 "MZ11_ShowPhoto(void)",
 "MZ11_PHOTO_MAX_BYTES",
 "f_open_char(&file,path,FA_READ|FA_OPEN_EXISTING)",
 "MZ5_PNGInfo(bytes,length,&w,&h)",
 "GRRLIB_DrawImg((640.0f-dw)/2.0f",
 "MZ12_RunSelectedMedia(mz11_media_category);return;",
 "MZ11_MediaScan();",
)
for item in checks:
    assert item in s,item
assert "1024x1024" in ui
assert 'static const char *photo[]={".png"};' in s
assert "MZ11_MEDIA_TOTAL_MAX 8192" in s
assert s.count("static void MZ11_MediaMove(int direction)")==1
assert s.count("static void MZ11_MediaScan(void)")==1
assert s.count("static void MZ11_ShowPhoto(void)")==1
print("Wii Media browser pagination and in-process native GX PNG module wired successfully")
