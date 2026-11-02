#!/usr/bin/env python3
"""MaizoNintendont v0.6: render redesign targeting 640x480 GX, 4:3 CRT.
Apply after integrate_v05.py. Fail on unexpected source changes.
The Nintendont kernel and game boot path are not changed.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
def section(begin,end,replacement):
    global s
    a=s.index(begin); b=s.index(end,a+len(begin))
    s=s[:a]+replacement+"\n"+s[b:]
section("static void MZ5_RenderFooter(const char *hint)\n{",
        "static void MZ5_DetailArt(",r'''
/* UI theme 0.6: 640x480 fixed geometry; no GPU shader dependency.
 * Gradients and glowing outlines use inexpensive GX filled rectangles. */
static void MZ6_Gradient(int x,int y,int w,int h,
                         u8 r0,u8 g0,u8 b0,u8 r1,u8 g1,u8 b1)
{
    int i,steps=16;
    for(i=0;i<steps;i++){
        int y0=y+(h*i)/steps, y1=y+(h*(i+1))/steps;
        int rr=r0+((int)r1-r0)*i/(steps-1);
        int gg=g0+((int)g1-g0)*i/(steps-1);
        int bb=b0+((int)b1-b0)*i/(steps-1);
        GRRLIB_Rectangle(x,y0,w,y1-y0+1,RGBA(rr,gg,bb,255),true);
    }
}
static void MZ6_Panel(int x,int y,int w,int h,bool selected)
{
    if(selected){
        GRRLIB_Rectangle(x-3,y-3,w+6,h+6,0x39245CFF,true);
        GRRLIB_Rectangle(x-2,y-2,w+4,h+4,0xBA78F9FF,true);
    }else GRRLIB_Rectangle(x-1,y-1,w+2,h+2,0x34304DFF,true);
    MZ6_Gradient(x,y,w,h,selected?39:23,selected?29:22,
                 selected?65:40,17,15,34);
}
static void MZ6_Pill(int x,int y,int w,int h,const char *label,bool active)
{
    MZ6_Panel(x,y,w,h,active);
    PrintFormat(12,active?0xF9EFFFFF:MZ_MUTED,x+12,y+7,"%.24s",label);
}
static void MZ5_RenderFooter(const char *hint)
{
    GRRLIB_Rectangle(0,443,640,37,0x100F20FF,true);
    GRRLIB_Rectangle(0,443,640,1,0x51416CFF,true);
    PrintFormat(12,0xD8CEE9FF,19,455,"%.90s",hint);
}
static void MZ5_Frame(const char *page)
{
    int i;
    MZ6_Gradient(0,0,640,480,10,9,29,21,13,39);
    /* soft console-style lighting, no expensive textures */
    for(i=0;i<10;i++){
        GRRLIB_Rectangle(0,77+i*12,640,12,
            RGBA(18+i/2,11+i/3,36+i,255),true);
    }
    GRRLIB_Rectangle(0,0,640,62,0x0F0B24FF,true);
    GRRLIB_Rectangle(0,61,640,2,0x6542A4FF,true);
    GRRLIB_Rectangle(17,12,37,37,0x6F45C4FF,true);
    GRRLIB_Rectangle(23,18,25,25,0x17102FFF,true);
    GRRLIB_Rectangle(28,22,15,17,0x9C78E5FF,true);
    PrintFormat(19,0xFFFFFFFF,65,13,"MaizoNintendont");
    PrintFormat(11,0xA57DEAFF,241,22,"v0.6");
    PrintFormat(11,0xBDB0D5FF,66,39,"GameCube Loader for Wii");
    MZ6_Pill(293,15,104,29,"Biblioteca",false);
    MZ6_Pill(404,15,92,29,"Favoritos",false);
    MZ6_Pill(503,15,115,29,UseSD?"SD  |  Opcoes":"USB |  Opcoes",false);
    GRRLIB_Rectangle(0,443,640,37,0x100F20FF,true);
    if(mz5_crt){
        GRRLIB_Rectangle(0,62,12,381,0x0E0B20FF,true);
        GRRLIB_Rectangle(628,62,12,381,0x0E0B20FF,true);
    }
}
static void MZ5_Card(int x,int y,int w,int h,bool selected)
{
    MZ6_Panel(x,y,w,h,selected);
}
static void MZ5_DrawLibrary(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,pos=ctx->games.posX+ctx->games.scrollX,focus=0;
    int first,visible=0;
    MZ5_Init();
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    first=(focus/MZ5_SLOTS)*MZ5_SLOTS;
    MZ5_Frame("BIBLIOTECA");
    MZ6_Panel(20,79,122,350,false);
    MZ6_Pill(25,99,112,32,"Todos os jogos",mz5_filter==0);
    MZ6_Pill(25,145,112,32,"Favoritos",mz5_filter==1);
    MZ6_Pill(25,191,112,32,"Recentes",mz5_filter==2);
    MZ6_Pill(25,237,112,32,"Colecoes",mz5_filter>=3);
    PrintFormat(12,0xB7A6D0FF,32,299,"Armazenamento");
    PrintFormat(12,0xB7A6D0FF,32,327,"Downloads");
    PrintFormat(12,0xB7A6D0FF,32,355,"Gerenciar saves");
    GRRLIB_Rectangle(154,79,465,31,0x211A38FF,true);
    PrintFormat(13,MZ_TEXT,167,88,"%.32s",
        mz5_query[0]?mz5_query:"JOGOS INSTALADOS");
    PrintFormat(12,0xC4A5FFFF,557,88,"%d/%d",n?focus+1:0,n);
    for(i=first;i<n&&i<first+MZ5_SLOTS;i++){
        int slot=i-first,idx=ids[i];
        int x=157+(slot%4)*115,y=119+(slot/4)*158;
        const gameinfo *g=&ctx->games.gi[idx];
        char id[7],title[24];
        bool selected=(idx==pos);
        MZ5_Card(x,y,108,145,selected);
        if(mz_cover_enabled&&MZ_Id(g,id)){
            if(strcmp(mz_texid[slot],id)){
                if(mz_tex[slot])GRRLIB_FreeTexture(mz_tex[slot]);
                mz_tex[slot]=MZ_LoadCover(g);
                memcpy(mz_texid[slot],id,7);
            }
            if(mz_tex[slot])
                GRRLIB_DrawImg(x+3,y+3,mz_tex[slot],0,
                    102.0f/mz_tex[slot]->w,113.0f/mz_tex[slot]->h,0xFFFFFFFF);
            else MZ_DrawFallback(x+3,y+3,102,113);
        } else MZ_DrawFallback(x+3,y+3,102,113);
        snprintf(title,sizeof(title),"%.15s",g->Name?g->Name:"");
        PrintFormat(11,0xF4EFFFFF,x+5,y+124,"%s",title);
        if(MZ_Id(g,id)&&MZ5_ListHas(mz5_favorites,mz5_favorites_n,id))
            GRRLIB_Rectangle(x+94,y+7,9,9,0xD7A1FFFF,true);
        visible++;
    }
    if(!visible)PrintFormat(DEFAULT_SIZE,MZ_MUTED,178,228,
        "%s",MZ_T("Nenhum jogo encontrado","No games found","Sin juegos"));
    MZ5_RenderFooter("A Detalhes   B Opcoes   Y Menu rapido   X Info   START USB/SD");
}
''')
# Preserve v0.5 helpers: dialogs, banner loader and metadata.
original=Path("src/maizo_v05_impl.h").read_text()
helpers=original[original.index("static void MZ5_ScreenMessage("):original.index("static void MZ5_DetailArt(")]
s=s.replace("static void MZ5_DetailArt(",helpers+"static void MZ5_DetailArt(",1)
section("static void MZ5_DetailArt(const gameinfo *g)\n{",
        "/* Per-game preferences use separate files;",r'''
static void MZ5_DetailArt(const gameinfo *g)
{
    char id[7];
    MZ6_Panel(24,86,592,188,false);
    if(!mz5_banner)mz5_banner=MZ5_LoadBanner(g);
    if(mz5_banner)
        GRRLIB_DrawImg(26,88,mz5_banner,0,
            588.0f/mz5_banner->w,184.0f/mz5_banner->h,0xFFFFFFFF);
    else {
        MZ6_Gradient(26,88,588,184,32,22,62,15,12,35);
        GRRLIB_Rectangle(31,92,3,174,0xB478E9FF,true);
        if(MZ_Id(g,id)&&mz5_detail_cover)
            GRRLIB_DrawImg(452,92,mz5_detail_cover,0,
                110.0f/mz5_detail_cover->w,
                165.0f/mz5_detail_cover->h,0xFFFFFFFF);
    }
}
static void MZ5_GamePrefsMenu(const gameinfo *g);
static void MZ5_SavesMenu(const gameinfo *g);
static bool MZ5_Details(const gameinfo *g)
{
    char id[7]={0},region[20],name[128];
    int focus=0;
    MZ5_Init();MZ_Id(g,id);
    MZ5_GetTitle(g,name,sizeof(name));
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    mz5_detail_cover=MZ_LoadCover(g);
    for(;;){
        int i;
        static const char *titles[4]={"JOGAR","CONFIG. JOGO","SAVES","FAVORITO"};
        MZ5_Frame("DETALHES");
        MZ5_DetailArt(g);
        PrintFormat(19,0xFFFFFFFF,44,105,"%.29s",name);
        snprintf(region,sizeof(region),"%s",id[3]=='P'?"PAL":id[3]=='E'?"NTSC-U":id[3]=='J'?"NTSC-J":"Auto");
        PrintFormat(13,0xE1D2FFFF,44,152,"ID %.6s   |   %s",id,region);
        PrintFormat(12,0xAFA3C8FF,44,181,"GameCube  |  %s",UseSD?"SD":"USB");
        PrintFormat(12,0xBEB1D7FF,44,215,"Selecione JOGAR para iniciar o titulo.");
        MZ6_Panel(25,289,591,94,false);
        for(i=0;i<4;i++)
            MZ6_Pill(39+i*144,310,132,50,titles[i],focus==i);
        PrintFormat(12,0xA98ADFFF,35,403,
            "INFORMACOES    CONFIG. DO JOGO    SAVES    CAPAS / BANNER");
        MZ5_RenderFooter("A Selecionar    B Voltar    ESQ/DIR Escolher");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Right(0))focus=(focus+1)%4;
        if(FPAD_Left(0))focus=(focus+3)%4;
        if(FPAD_OK(0)){
            if(focus==0){
                if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
                if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
                return true;
            }
            if(focus==1)MZ5_GamePrefsMenu(g);
            if(focus==2)MZ5_SavesMenu(g);
            if(focus==3)MZ5_Favorite(g);
        }
    }
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    return false;
}
''')
# Replace only the rendering portion of QuickMenu, retain action handling.
a=s.index('static void MZ5_QuickMenu(')
b=s.index('        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();',a)
s=s[:a]+r'''static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)
{
    static const char *items[]={"Pesquisar jogos","Todos os jogos",
        "Favoritos","Recentes","Adicionar/remover favorito","Gerenciador de capas",
        "Baixar metadados (titulos)","Saves do jogo","USB / SD e atualizar",
        "Diagnostico USB / HID","Keymapper intuitivo","Modo CRT",
        "Modo seguro","Interface / Idiomas","Colecoes","Voltar"};
    static const char *groups[]={"BIBLIOTECA","GERAL","CONTROLES",
        "ARMAZENAMENTO","SAVES","DOWNLOADS","INTERFACE","AVANCADO"};
    int focus=0,i;
    MZ5_Init();
    for(;;){
        MZ5_Frame("CONFIGURACOES");
        MZ6_Panel(19,82,192,346,false);
        MZ6_Panel(223,82,396,346,false);
        PrintFormat(17,0xFFFFFFFF,239,96,"Configuracoes");
        PrintFormat(12,0xA9A0C0FF,238,124,"MaizoNintendont v0.6");
        for(i=0;i<8;i++){
            int y=97+i*39;
            MZ6_Pill(27,y,174,33,groups[i],focus/2==i);
        }
        for(i=0;i<16;i++){
            int row=i%8,col=i/8,y=159+row*32,x=col?428:235;
            int w=col?177:187;
            GRRLIB_Rectangle(x,y,w,30,focus==i?0x674399FF:0x211C39FF,true);
            PrintFormat(11,focus==i?0xFFFFFFFF:0xC4B6D8FF,
                x+7,y+8,"%.26s",items[i]);
        }
        MZ5_RenderFooter("A Selecionar    B Voltar    D-PAD Navegar");
'''+s[b:]
# Fix wrong horizontal index modulo in previous version.
s=s.replace('focus=(focus+8)%15;','focus=(focus+8)%16;')
p.write_text(s)
print("MaizoNintendont v0.6 UI source generated")
