#!/usr/bin/env python3
"""Static GameCube ID art gallery tests. No images fetched from unreliable URLs."""
from pathlib import Path
import sys
s=(Path(sys.argv[1])/"loader/include/maizo_v05_impl.h").read_text()
for t in ["static void MZ8_ArtDetails(const gameinfo *g)","static int MZ8_ArtPrefType(const char *id)",
          "static int MZ8_SaveArtPref(const char *id,int kind)",
          "static const char *MZ8_ArtFolder(int idx)",
          "MZ8_LoadNamedPNG(","MZ8_LoadGalleryArt(","MZ8_SaveArtPref(id,focus)",
          "MZ8_FreeHomeArt();","MZ8_ArtDetails(g);","artpref_%s.bin",
          "MZ8_ArtFolder(MZ8_ArtPrefType(id))"]:
    assert t in s,t
assert s.count('if(focus==5)MZ8_ArtDetails(g);')==1
assert '"FAVORITO","ARTES"};' in s
for kind in ['"covers"','"coverfull"','"banners"','"logos"','"screenshots"','"backgrounds"','"alternates"']:
    assert kind in s,kind
assert 'data[5]!=(u8)(data[4]^0xB7)' in s
assert "(data[4]!=2&&data[4]!=4&&data[4]!=5&&data[4]!=6)" in s
assert "if(tex)GRRLIB_FreeTexture(tex);" in s
print("PASS: local gallery, per-game art select, checksum and texture freeing")

# The gallery integration must not drop the opening brace of the existing
# renderer. Earlier static assertions missed this and CI failed at GCC.
import re
assert len(re.findall(r"(?m)^static void MZ8_DrawHomeArt\(const gameinfo \*g\)\n\{", s))==1, (
    "MZ8_DrawHomeArt must have an opening brace immediately after its signature")
assert len(re.findall(r"(?m)^static int MZ8_ArtPrefType\(const char \*id\);", s))==1
assert len(re.findall(r"(?m)^static const char \*MZ8_ArtFolder\(int idx\);", s))==1
