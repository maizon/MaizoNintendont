#!/usr/bin/env python3
"""MaizoNintendont v0.6.1 loader navigation and HID visibility fixes.

Run AFTER v0.6 UI integration. Only loader UI/HID status paths change;
the GameCube kernel, in-game USB parser and game boot path are not modified.
"""
from pathlib import Path
import sys
base=Path(sys.argv[1])/"loader"
menu=base/"source/menu.c"
impl=base/"include/maizo_v05_impl.h"
hid=base/"source/HID.c"
pad=base/"source/FPad.c"

def one(s,old,new):
    n=s.count(old)
    if n != 1:
        raise RuntimeError(f"Expected exactly one patch anchor, found {n}: {old[:100]!r}")
    return s.replace(old,new,1)

# 8 fully navigable library sidebar choices, not visual-only decorations.
s=impl.read_text()
s=one(s,"static int mz5_safe;",
      "static int mz5_safe;\n"
      "/* 0: cover-grid; 1: actionable left sidebar (v0.6.1) */\n"
      "static int mz6_nav_area;\n"
      "static int mz6_nav_item;")
begin=s.index('    MZ6_Panel(20,79,122,350,false);',s.index("static void MZ5_DrawLibrary(MenuCtx *ctx)"))
end=s.index("    GRRLIB_Rectangle(154,79,465,31,0x211A38FF,true);",begin)
s=s[:begin]+'''    MZ6_Panel(20,79,122,350,false);
    {
        static const char *const labels[]={
            "Todos jogos","Favoritos","Recentes","Colecoes",
            "USB / SD","Capas","Saves","Opcoes"
        };
        int side;
        for(side=0;side<8;side++){
            int active=(mz6_nav_area==1 && mz6_nav_item==side);
            int filtered=(side==0&&mz5_filter==0)||
                (side==1&&mz5_filter==1)||
                (side==2&&mz5_filter==2)||
                (side==3&&mz5_filter>=3);
            MZ6_Pill(25,95+side*39,112,30,labels[side],active||filtered);
            if(active){
                GRRLIB_Rectangle(23,95+side*39,3,30,0xFFFFFFFF,true);
            }
        }
    }
'''+s[end:]
s=one(s,'MZ5_RenderFooter("A Detalhes   B Opcoes   Y Menu rapido   X Info   START USB/SD");',
      'MZ5_RenderFooter(mz6_nav_area?"A Menu   DIR Capas   B Config.   Y Menu rapido":'
      '"A Detalhes   ESQ Menu   B Config.   Y Menu rapido   START USB/SD");')
# Make advanced settings two-column action list group selectors interactive.
anchor="    int focus=0,i;\n    MZ5_Init();\n    for(;;){\n        MZ5_Frame(\"CONFIGURACOES\");"
replacement='''    /* Categories now work as navigation, not decorative text.
     * groupByItem maps all 16 original actions to the sidebar groups. */
    static const u8 groupByItem[16]={
       0,0,0,0,0,5,5,4,3,2,2,6,7,6,0,1
    };
    static const u8 firstItem[8]={0,15,9,8,7,5,11,12};
    int focus=0,i,group=0,area=0;
    MZ5_Init();
    for(;;){
        MZ5_Frame("CONFIGURACOES");'''
s=one(s,anchor,replacement)
s=one(s,"groups[i],focus/2==i);","groups[i],(area==0&&group==i)||\n                (area==1&&groupByItem[focus]==i));")
s=one(s,"focus==i?0x674399FF:0x211C39FF,true);",
      "(area==1&&focus==i)?0x674399FF:0x211C39FF,true);")
s=one(s,"PrintFormat(11,focus==i?0xFFFFFFFF:0xC4B6D8FF,",
      "PrintFormat(11,(area==1&&focus==i)?0xFFFFFFFF:0xC4B6D8FF,")
s=one(s,'MZ5_RenderFooter("A Selecionar    B Voltar    D-PAD Navegar");\n'
      '        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();\n'
      '        if(Shutdown)LoaderShutdown();\n'
      '        if(FPAD_Cancel(0)||FPAD_Start(0))break;\n'
      '        if(FPAD_Up(0))focus=(focus+15)%16;\n'
      '        if(FPAD_Down(0))focus=(focus+1)%16;\n'
      '        if(FPAD_Left(0)||FPAD_Right(0))focus=(focus+8)%16;\n'
      '        if(!FPAD_OK(0))continue;',
      '''MZ5_RenderFooter(area?"A Selecionar   B Categorias   ESQ/DIR Colunas":
                                 "A Abrir categoria   B Voltar   D-PAD Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Start(0))break;
        if(FPAD_Cancel(0)){
            if(area)area=0;
            else break;
            continue;
        }
        if(!area){
            if(FPAD_Up(0))group=(group+7)%8;
            if(FPAD_Down(0))group=(group+1)%8;
            if(FPAD_Right(0)||FPAD_OK(0)){
                focus=firstItem[group];
                area=1;
            }
            continue;
        }
        if(FPAD_Up(0))focus=(focus&8)|((focus+7)%8);
        if(FPAD_Down(0))focus=(focus&8)|((focus+1)%8);
        if(FPAD_Left(0)){
            if(focus>=8)focus-=8;
            else {area=0;group=groupByItem[focus];}
        }
        if(FPAD_Right(0)&&focus<8)focus+=8;
        if(!FPAD_OK(0))continue;''')
# Existing diagnostics now report the actually loaded ini, not just a guessed path.
s=one(s,"extern volatile u32 MaizoHID_ConfigBytes;",
      "extern volatile u32 MaizoHID_ConfigBytes;\n"
      "extern char MaizoHID_ConfigPath[48];")
s=one(s,'        PrintFormat(12,MZ_MUTED,45,258,\n'
      '            "Botoes HID/GC detectados (hex): %04lX",',
      '        PrintFormat(11,MZ_MUTED,45,240,"Carregado: %.45s",\n'
      '            MaizoHID_ConfigPath[0]?MaizoHID_ConfigPath:"Nenhum INI localizado");\n'
      '        PrintFormat(12,MZ_MUTED,45,270,\n'
      '            "Botoes HID/GC detectados (hex): %04lX",')
impl.write_text(s)

# UpdateGameSelectMenu: keep original game logic, but allow A to activate all
# 8 sidebar widgets and LEFT from first cover; no X or Y required to access it.
s=menu.read_text()
start=s.index("static bool UpdateGameSelectMenu(MenuCtx *ctx)\n{")
end=s.index("/**\n * Get a description for the Settings menu.",start)
replacement=r'''static bool UpdateGameSelectMenu(MenuCtx *ctx)
{
    int count=ctx->games.gamecount;
    int pos=ctx->games.posX+ctx->games.scrollX;
    int next=-1,rank=0,k;
    MZ5_Init();

    /* Sidebar can be opened even when library/filter contains zero games. */
    if(mz6_nav_area) {
        if(FPAD_Up_Repeat(ctx)) mz6_nav_item=(mz6_nav_item+7)%8;
        else if(FPAD_Down_Repeat(ctx)) mz6_nav_item=(mz6_nav_item+1)%8;
        else if(FPAD_Right_Repeat(ctx)) mz6_nav_area=0;
        if(FPAD_OK(0)){
            int item=mz6_nav_item;
            mz6_nav_area=0;
            if(item>=0 && item<=2){
                mz5_filter=item;
                MZ_ReleaseTextures();
                pos=MZ5_Navigate(ctx->games.gi,count,0,0);
                if(pos>=0) {ctx->games.posX=0;ctx->games.scrollX=pos;}
            }else if(item==3){
                MZ5_CollectionMenu(count>0&&pos>=0&&pos<count?
                    &ctx->games.gi[pos]:NULL);
                pos=MZ5_Navigate(ctx->games.gi,count,0,0);
                if(pos>=0){ctx->games.posX=0;ctx->games.scrollX=pos;}
            }else if(item==4){
                MZ5_Storage();
            }else if(item==5){
                MZ_CoverMenu(ctx->games.gi,count);
            }else if(item==6){
                if(count>0&&pos>=0&&pos<count)
                    MZ5_SavesMenu(&ctx->games.gi[pos]);
            }else if(item==7){
                MZ5_QuickMenu(ctx->games.gi,count,pos);
                pos=MZ5_Navigate(ctx->games.gi,count,pos,0);
                if(pos>=0){ctx->games.posX=0;ctx->games.scrollX=pos;}
            }
            if(item==3||item==5||item==6||item==7)
                MZ_ReleaseTextures();
        }
        ctx->redraw=true;
        if(ctx->redraw)MZ5_DrawLibrary(ctx);
        return false;
    }

    ctx->games.canBeBooted=(count>0&&MZ5_Visible(ctx->games.gi,count,NULL)>0);
    if(!ctx->games.canBeBooted){
        ctx->games.canShowInfo=false;
        if(FPAD_Left_Repeat(ctx)){
            mz6_nav_area=1;
            ctx->redraw=true;
        }
        if(ctx->redraw)MZ5_DrawLibrary(ctx);
        return false;
    }
    if(pos<0||pos>=count||!MZ5_Match(&ctx->games.gi[pos])){
        next=MZ5_Navigate(ctx->games.gi,count,0,0);
        if(next>=0)pos=next;
        ctx->games.posX=0;
        ctx->games.scrollX=pos;
        ctx->redraw=true;
    }
    ctx->games.canShowInfo=(IsWiiU()&&!isWiiVC)||pos!=0;
    if(FPAD_X(0)&&ctx->games.canShowInfo){
        ShowGameInfo(&ctx->games.gi[pos]);
        ctx->redraw=true;
    }
    /* LEFT when on the first cover-column enters the functional sidebar. */
    for(k=0;k<count;k++){
        if(MZ5_Match(&ctx->games.gi[k])){
            if(k==pos)break;
            rank++;
        }
    }
    if(FPAD_Left_Repeat(ctx)){
        if(rank%4==0){
            mz6_nav_area=1;
            ctx->redraw=true;
            MZ5_DrawLibrary(ctx);
            return false;
        }
        next=MZ5_Navigate(ctx->games.gi,count,pos,-1);
    }else if(FPAD_Right_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,1);
    else if(FPAD_Down_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,4);
    else if(FPAD_Up_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,-4);
    if(next>=0&&next!=pos){
        ctx->games.posX=0;
        ctx->games.scrollX=next;
        ctx->redraw=true;
        ctx->saveSettings=true;
        if((ncfg->Config&NIN_CFG_CHEATS)&&(ncfg->Config&NIN_CFG_CHEAT_PATH))
            ncfg->Config&=~(NIN_CFG_CHEATS|NIN_CFG_CHEAT_PATH);
        pos=next;
    }
    if(FPAD_OK(0)){
        if(MZ5_Details(&ctx->games.gi[pos])){
            ctx->selected=true;
            return true;
        }
        ctx->redraw=true;
    }
    if(ctx->redraw)MZ5_DrawLibrary(ctx);
    return false;
}
'''
s=s[:start]+replacement+"\n"+s[end:]
menu.write_text(s)

# HID.ini files are handled by original HIDUpdateRegisters and interpreted by
# PADReadGC. Show the exact selected path, including sd/controller.ini fallbacks.
s=hid.read_text()
s=one(s,"volatile u32 MaizoHID_ConfigStatus=0,MaizoHID_ConfigBytes=0;",
      "volatile u32 MaizoHID_ConfigStatus=0,MaizoHID_ConfigBytes=0;\n"
      "char MaizoHID_ConfigPath[48]={0};")
s=one(s,"MaizoHID_ConfigStatus=0;MaizoHID_ConfigBytes=0;",
      "MaizoHID_ConfigStatus=0;MaizoHID_ConfigBytes=0;\n"
      "\tMaizoHID_ConfigPath[0]=0;")
s=one(s,'\tif (res == FR_OK)\n\t{\n\t\tsize_t fsize',
      '\tif (res == FR_OK)\n\t{\n'
      '\t\tsnprintf(MaizoHID_ConfigPath,sizeof(MaizoHID_ConfigPath),\n'
      '\t\t         "%s",filenames[i]);\n'
      '\t\tsize_t fsize')
hid.write_text(s)

# Recovery shortcut in keymapper must match what UI actually tells the user.
s=pad.read_text()
s=one(s,'if((PAD_Pressed & (PAD_BUTTON_START|PAD_BUTTON_X|PAD_BUTTON_Y)) ==\n'
        '\t   (PAD_BUTTON_START|PAD_BUTTON_X|PAD_BUTTON_Y))',
      'if(((PAD_Pressed & (PAD_BUTTON_START|PAD_BUTTON_X|PAD_BUTTON_Y)) ==\n'
      '\t    (PAD_BUTTON_START|PAD_BUTTON_X|PAD_BUTTON_Y)) ||\n'
      '\t   ((PAD_Pressed & (PAD_BUTTON_START|PAD_TRIGGER_L|PAD_TRIGGER_R)) ==\n'
      '\t    (PAD_BUTTON_START|PAD_TRIGGER_L|PAD_TRIGGER_R)))')
pad.write_text(s)
print("Maizo v0.6.1: sidebar, settings navigation, HID .ini path, keymap recovery patched")
