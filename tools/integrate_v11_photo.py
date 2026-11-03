#!/usr/bin/env python3
"""Add a real bounded native-GX PNG photo viewer to the Media dashboard."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
photo=("static bool MZ5_PNGInfo(const u8 *png,u32 size,u32 *w,u32 *h);\n"\n       +Path("src/maizo_v11_photo.inc").read_text())
def once(old,new):
    global s
    assert s.count(old)==1,(old[:95],s.count(old))
    s=s.replace(old,new,1)
once("static void MZ11_MediaOpen(void)",photo+
     "\nstatic void MZ11_MediaOpen(void)")
once('static const char *photo[]={".png",".jpg",".jpeg",".bmp"};',
     'static const char *photo[]={".png"};')
once("else{list=photo;count=4;}","else{list=photo;count=1;}")
once('    if(!mz11_media_dirs[mz11_media_pos]){\n'
     '        snprintf(mz11_media_message,sizeof(mz11_media_message),',
     '    if(!mz11_media_dirs[mz11_media_pos]){\n'
     '        if(mz11_media_category==2){MZ11_ShowPhoto();return;}\n'
     '        snprintf(mz11_media_message,sizeof(mz11_media_message),')
once('    snprintf(next,sizeof(next),"%.191s/%.90s",\n'
     '        mz11_media_path,mz11_media_names[mz11_media_pos]);',
     '    if(strlen(mz11_media_path)+strlen(mz11_media_names[mz11_media_pos])+2'
     '>=sizeof(next)){\n'
     '        snprintf(mz11_media_message,sizeof(mz11_media_message),'
     '"Caminho muito longo.");return;\n'
     '    }\n'
     '    snprintf(next,sizeof(next),"%s/%s",'
     'mz11_media_path,mz11_media_names[mz11_media_pos]);')
once('MZ5_RenderFooter("L/R Dash   ESQ/DIR Categoria   A Pasta   B Voltar");',
     'MZ5_RenderFooter("L/R Dash   ESQ/DIR Categoria   A Abrir   B Voltar");')
p.write_text(s)
print("Maizo v1.1: safe path handling and bounded PNG photo viewer")
