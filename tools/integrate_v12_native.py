#!/usr/bin/env python3
"""Use in-process Maizo media modules; remove the former WiiMC .dol handoff.

WiiMC's MPlayer needs an actual in-process port to the new ABI; this patch
does NOT misrepresent playback as available. Existing PNG photo code remains.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
p=root/"include/maizo_v05_impl.h"
g=root/"source/grrlib.c"
m=root/"source/menu.c"
(root/"include/maizo_media_abi_v1.h").write_text(
    Path("src/maizo_media_abi_v1.h").read_text())
s=g.read_text()
anchor="void  GRRLIB_Exit (void)"
assert s.count(anchor)==1,(anchor,s.count(anchor))
s=s.replace(anchor,Path("src/maizo_v11_video_backend.inc").read_text()
            +"\n"+anchor,1)
g.write_text(s)
s=p.read_text()
anchor="static void MZ11_MediaOpen(void)"
assert s.count(anchor)==1
s=s.replace(anchor,Path("src/maizo_media_native_v12.inc").read_text()
            +"\n"+anchor,1)
photo="if(mz11_media_category==2){MZ11_ShowPhoto();return;}"
assert s.count(photo)==1
s=s.replace(photo,
    "if(!mz11_media_dirs[mz11_media_pos]){\n"
    "            MZ12_RunSelectedMedia(mz11_media_category);return;\n"
    "        }",1)
# MediaOpen already wraps file handling inside an if (!is_dir). Because we
# replaced only the old photo shortcut, remove the unreachable next fallback.
fallback='snprintf(mz11_media_message,sizeof(mz11_media_message),\n            "Motor de reproducao nao instalado.");'
assert s.count(fallback)==1
s=s.replace(fallback,
    'snprintf(mz11_media_message,sizeof(mz11_media_message),\n'
    '            "Modulo de midia nativo nao disponivel.");',1)
anchor="static void MZ5_QuickMenu("
assert s.count(anchor)==1
s=s.replace(anchor,
    Path("src/maizo_media_modules_menu_v12.inc").read_text()+"\n"+
    Path("src/maizo_v11_video_menu.inc").read_text()+"\n"+
    Path("src/maizo_wiimc3_settings_menu.inc").read_text()+"\n"+anchor,1)
p.write_text(s)
s=m.read_text()
anchor="static bool UpdateGameSelectMenu(MenuCtx *ctx)\n{"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n    MZ11_LoadVideo();\n",1)
m.write_text(s)
print("Maizo native media ABI: no .dol chainloading; PNG module registered")
