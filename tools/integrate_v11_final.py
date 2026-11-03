#!/usr/bin/env python3
"""v1.1 one-way external DOL loader, WiiMC argv autoplay, and loader-only VI modes.

The media decoder remains the independently licensed WiiMC-SSLC binary,
not an in-process library. All changes are Wii loader only, not GC kernel.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
p=root/"include/maizo_v05_impl.h"
g=root/"source/grrlib.c"
m=root/"source/menu.c"
(root/"source/maizo_v11_launch.c").write_text(
    Path("src/maizo_v11_launch.c").read_text())
(root/"source/maizo_v11_trampoline.S").write_text(
    Path("src/maizo_v11_trampoline.S").read_text())
s=g.read_text()
anchor="void  GRRLIB_Exit (void)"
assert s.count(anchor)==1
s=s.replace(anchor,Path("src/maizo_v11_video_backend.inc").read_text()+
            "\n"+anchor,1)
g.write_text(s)
s=p.read_text()
anchor="static void MZ11_MediaOpen(void)"
assert s.count(anchor)==1
s=s.replace(anchor,"extern int MZ11_BootDol(const char *,const char *);\n"+
            anchor,1)
anchor='        if(mz11_media_category==2){MZ11_ShowPhoto();return;}\n'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+r'''        if(mz11_media_category<2){
            char filepath[336];
            int ret;
            const char *root=strncmp(mz11_media_path,"usb:",4)==0?
                              "usb1":"sd1";
            const char *sub=strchr(mz11_media_path,':');
            if(!sub || strlen(sub)+strlen(mz11_media_names[mz11_media_pos])+6
                      >=sizeof(filepath)){
                snprintf(mz11_media_message,sizeof(mz11_media_message),
                         "Caminho longo para WiiMC.");return;
            }
            snprintf(filepath,sizeof(filepath),"%s:%s/%s",
                    root,sub+1,mz11_media_names[mz11_media_pos]);
            ret=MZ11_BootDol("sd:/apps/wiimc/boot.dol",filepath);
            if(ret==-3)
                ret=MZ11_BootDol("usb:/apps/wiimc/boot.dol",filepath);
            snprintf(mz11_media_message,sizeof(mz11_media_message),
                "WiiMC indisponivel/nao iniciado (%d).",ret);
            return;
        }
''',1)
anchor="static void MZ5_QuickMenu("
assert s.count(anchor)==1
s=s.replace(anchor,Path("src/maizo_v11_module_menu.inc").read_text()+
            "\n"+Path("src/maizo_v11_video_menu.inc").read_text()+
            "\n"+anchor,1)
p.write_text(s)
s=m.read_text()
anchor="static bool UpdateGameSelectMenu(MenuCtx *ctx)\n{"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n    MZ11_LoadVideo();\n",1)
m.write_text(s)
print("v1.1 runtime DOL loader and WiiMC argv/VI menu integrated")
