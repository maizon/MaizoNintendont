#!/usr/bin/env python3
"""Integrate MAIZO PS1-native entry point and paged PS1 browser.

This is deliberately NOT a claim that WiiSX 4.2.2 is linked. Original WiiSX
needs a real in-process port and controller/audio/GX/FatFs arbitration.
No external DOL launch or BIOS bytes are introduced.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])/"loader"
p=root/"include/maizo_v05_impl.h"
m=root/"source/menu.c"
header=root/"include/maizo_ps1_backend_v1.h"
header.write_text(Path("src/maizo_ps1_backend_v1.h").read_text())

s=p.read_text()
anchor="static void MZ7_DrawHome(MenuCtx *ctx)\n{"
assert s.count(anchor)==1,("ps1 browser anchor",s.count(anchor))
ps1=Path("src/maizo_ps1_menu.inc").read_text()
inject="static void MZPS1_Draw(void)"
assert ps1.count(inject)==1
ps1=ps1.replace(inject,Path("src/maizo_ps1_settings.inc").read_text()+
                "\n"+inject,1)
s=s.replace(anchor,"static bool MZ5_Confirm(const char *,const char *);\n"+ps1+"\n"+anchor,1)
old="    if(mz11_dashboard){MZ11_DrawMedia();return;}"
assert s.count(old)==2,("two UI roots",s.count(old))
s=s.replace(old,
    "    if(mz11_dashboard==1){MZ11_DrawMedia();return;}\n"
    "    if(mz11_dashboard==2){MZPS1_Draw();return;}")
p.write_text(s)

s=m.read_text()
old="        mz11_dashboard^=1;"
assert s.count(old)==1,("shoulder dashboard state",s.count(old))
s=s.replace(old,"        mz11_dashboard=(mz11_dashboard+(right?1:2))%3;",1)

old="""        if(mz11_dashboard){
            mz11_media_loaded=0;
            mz11_media_depth=0;
            mz11_media_page=0;
            mz11_media_path[0]=0;
            MZ11_DrawMedia();
        }else{
            MZ5_DrawLibrary(ctx);
        }"""
assert s.count(old)==1,("dashboard switch",s.count(old))
new="""        if(mz11_dashboard==1){
            mz11_media_loaded=0;
            mz11_media_depth=0;
            mz11_media_page=0;
            mz11_media_path[0]=0;
            MZ11_DrawMedia();
        }else if(mz11_dashboard==2){
            mzps1_loaded=0;
            MZPS1_Draw();
        }else{
            MZ5_DrawLibrary(ctx);
        }"""
s=s.replace(old,new,1)

anchor="    if(mz11_dashboard){\n        bool changed=false;"
assert s.count(anchor)==1,("media controls",s.count(anchor))
ps1="""    if(mz11_dashboard==2){
        bool changed=false;
        if(FPAD_Down_Repeat(ctx)){MZPS1_Move(1);changed=true;}
        else if(FPAD_Up_Repeat(ctx)){MZPS1_Move(-1);changed=true;}
        else if(FPAD_OK(0)){MZPS1_Open();changed=true;}
        else if(FPAD_X(0)){MZPS1_SettingsMenu();changed=true;}
        else if(FPAD_Cancel(0)){
            if(mzps1_depth)MZPS1_Back();
            else mz11_dashboard=0;
            changed=true;
        }
        if(changed||ctx->redraw){
            if(mz11_dashboard==2)MZPS1_Draw();
            else MZ5_DrawLibrary(ctx);
            ctx->redraw=true;
        }
        return false;
    }
"""
s=s.replace(anchor,ps1+"    if(mz11_dashboard==1){\n        bool changed=false;",1)
m.write_text(s)
print("PS1: 3 dashboard tabs, real FAT image library, native-only WiiSX ABI (core NOT linked)")
