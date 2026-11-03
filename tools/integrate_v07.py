#!/usr/bin/env python3
"""Maizo Home v0.7 loader-only integration, applied after v0.6.1.

Changes renderer and menu navigation. The original ARM kernel, IOS, GameCube
game code and video boot pathways are deliberately not modified here.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])/"loader"
impl=root/"include/maizo_v05_impl.h"
menu=root/"source/menu.c"

def once(s, old, new):
    n=s.count(old)
    if n!=1:
        raise RuntimeError("v0.7 anchor count %d, expected one: %s" % (n,old[:88]))
    return s.replace(old,new,1)

def segment(s,start,end,body):
    a=s.index(start)
    b=s.index(end,a+len(start))
    return s[:a]+body+"\n"+s[b:]

s=impl.read_text()
s=once(s,"#define MAIZO_V05_IMPL","#define MAIZO_V05_IMPL\n"
    '#include "house_png.h"\n#include "grid_3x3_png.h"\n'
    '#include "heart_png.h"\n#include "settings_png.h"')
s=once(s,"static int mz6_nav_item;","static int mz6_nav_item;\n"
    "/* v0.7 independent visual choices, persisted separately from nincfg.bin */\n"
    "static int mz7_view=0; /* 0 Home, 1 Library */\n"
    "static int mz7_columns=3;\n"
    "static int mz7_pad=0; /* 0 GC, 1 PS, 2 Xbox, 3 Switch, 4 Generic */\n"
    "static int mz7_loaded=0;\n")

theme=r"""
/* Graphite palette / efficient 640x480 GX drawing. */
static void MZ7_Gradient(int x,int y,int w,int h,int a,int b)
{
    int i;
    for(i=0;i<12;i++){
        int yy=y+(h*i)/12, hh=(h*(i+1))/12-(h*i)/12+1;
        int z=a+(b-a)*i/11;
        GRRLIB_Rectangle(x,yy,w,hh,RGBA(z,z+2,z+7,255),true);
    }
}
static void MZ6_Gradient(int x,int y,int w,int h,
                         u8 r0,u8 g0,u8 b0,u8 r1,u8 g1,u8 b1)
{
    int i;
    for(i=0;i<12;i++){
        int yy=y+(h*i)/12,hh=(h*(i+1))/12-(h*i)/12+1;
        GRRLIB_Rectangle(x,yy,w,hh,
            RGBA(r0+((int)r1-r0)*i/11,g0+((int)g1-g0)*i/11,
                 b0+((int)b1-b0)*i/11,255),true);
    }
}
static void MZ6_Panel(int x,int y,int w,int h,bool selected)
{
    GRRLIB_Rectangle(x-2,y-2,w+4,h+4,
        selected?0xA5A8CFFF:0x41444CFF,true);
    MZ7_Gradient(x,y,w,h,selected?57:41,selected?39:30);
}
static void MZ6_Pill(int x,int y,int w,int h,const char *label,bool selected)
{
    MZ6_Panel(x,y,w,h,selected);
    PrintFormat(12,selected?0xFFFFFFFF:0xD2D5DCFF,
        x+9,y+((h-13)/2),"%.23s",label);
}
static void MZ7_Load(void)
{
    FIL f;
    char path[160],b[8]={0};
    UINT rd=0;
    if(mz7_loaded)return;
    mz7_loaded=1;
    MZ5_Init();
    MZ5_Path(path,sizeof(path),"home07.cfg");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        if(f_size(&f)==sizeof(b) &&
           f_read(&f,b,sizeof(b),&rd)==FR_OK && rd==sizeof(b) &&
           !memcmp(b,"MZ07",4) &&
           b[4]<=1 && (b[5]==3||b[5]==4) && b[6]<=4){
            mz7_view=b[4];
            mz7_columns=b[5];
            mz7_pad=b[6];
        }
        f_close(&f);
    }
}
static void MZ7_Save(void)
{
    FIL f;UINT wr=0;char path[164];
    char b[8]={'M','Z','0','7',0,0,0,0};
    MZ5_Dir();
    MZ5_Path(path,sizeof(path),"home07.cfg");
    b[4]=(char)mz7_view;
    b[5]=(char)mz7_columns;
    b[6]=(char)mz7_pad;
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        f_write(&f,b,sizeof(b),&wr);
        f_close(&f);
    }
}
static GRRLIB_texImg *mz7_icons[4];
static void MZ7_Icon(int which,int x,int y,int size)
{
    const u8 *sources[4]={house_png,grid_3x3_png,heart_png,settings_png};
    GRRLIB_texImg *t;
    if(which<0||which>=4)return;
    if(!mz7_icons[which])
        mz7_icons[which]=GRRLIB_LoadTexturePNG(sources[which]);
    t=mz7_icons[which];
    if(t&&t->w&&t->h)
        GRRLIB_DrawImg(x,y,t,0,(float)size/t->w,(float)size/t->h,0xFFFFFFFF);
}
static const char *MZ7_ProfileName(void)
{
    static const char *names[]={"GameCube","PlayStation","Xbox","Switch","Generico"};
    return names[(mz7_pad>=0&&mz7_pad<=4)?mz7_pad:0];
}
static const char *MZ7_ButtonLetter(int action)
{
    /* action 0 confirm, 1 back, 2 game options, 3 library/home */
    static const char *prompts[5][4]={
        {"A","B","X","Y"}, {"X","O","[]","TRI"},
        {"A","B","X","Y"}, {"A","B","X","Y"},
        {"1","2","3","4"}
    };
    return prompts[(mz7_pad>=0&&mz7_pad<=4)?mz7_pad:0][action];
}
static void MZ7_ButtonBadge(int x,int y,int action)
{
    u32 stroke=0x9297A3FF,fill=0x31343CFF;
    if(mz7_pad==1){
        static const u32 pscolors[]={0x66C2EAFF,0xFF7B8AFF,0xF3AACFFF,0xA3DAA6FF};
        stroke=pscolors[action];
    }
    GRRLIB_Rectangle(x,y,32,24,stroke,true);
    GRRLIB_Rectangle(x+2,y+2,28,20,fill,true);
    PrintFormat(11,0xFFFFFFFF,x+5,y+5,"%.4s",MZ7_ButtonLetter(action));
}
static void MZ5_RenderFooter(const char *hint)
{
    GRRLIB_Rectangle(0,442,640,38,0x22252BFF,true);
    GRRLIB_Rectangle(0,442,640,1,0x434750FF,true);
    if(hint&&*hint)PrintFormat(12,0xDDE0E8FF,18,455,"%.93s",hint);
}
static void MZ7_FooterControls(void)
{
    int i;
    static const char *actions[]={"Jogar","Opcoes","Inic./Bib.","Config."};
    static const int buttons[]={0,2,3,1};
    MZ5_RenderFooter("");
    for(i=0;i<4;i++){
        int x=19+i*155;
        MZ7_ButtonBadge(x,448,buttons[i]);
        PrintFormat(12,0xDDE0E8FF,x+39,455,"%s",actions[i]);
    }
}
static void MZ5_Frame(const char *page)
{
    MZ7_Gradient(0,0,640,480,30,40);
    GRRLIB_Rectangle(0,0,640,63,0x22252BFF,true);
    GRRLIB_Rectangle(0,61,640,2,0x50545EFF,true);
    MZ7_Icon(0,22,18,25);
    PrintFormat(19,0xF1F3F7FF,55,11,"MAIZO");
    PrintFormat(12,0xACB0BCFF,56,38,"GameCube Launcher");
    PrintFormat(12,0xC6C4DDFF,190,18,"v0.7");
    PrintFormat(12,0xDBDDE5FF,365,21,"%s",page?page:"");
    PrintFormat(12,0xB5BAC8FF,558,21,"%s",UseSD?"SD":"USB");
    GRRLIB_Rectangle(0,442,640,38,0x22252BFF,true);
}
"""
s=segment(s,"static void MZ6_Gradient(", "static void MZ5_Card(",theme)

library=r"""
static void MZ7_DrawCoverCard(const gameinfo *g,int slot,
                            int x,int y,int w,int h,bool focused)
{
    char id[7]={0};
    const char *name=g&&g->Name?g->Name:"Jogo";
    int art_h=h-33;
    MZ6_Panel(x,y,w,h,focused);
    if(g&&mz_cover_enabled&&MZ_Id(g,id)){
        if(strcmp(mz_texid[slot],id)){
            if(mz_tex[slot])GRRLIB_FreeTexture(mz_tex[slot]);
            mz_tex[slot]=MZ_LoadCover(g);
            memcpy(mz_texid[slot],id,7);
        }
        if(mz_tex[slot])
            GRRLIB_DrawImg(x+4,y+4,mz_tex[slot],0,
                (float)(w-8)/mz_tex[slot]->w,
                (float)(art_h-4)/mz_tex[slot]->h,0xFFFFFFFF);
        else MZ_DrawFallback(x+4,y+4,w-8,art_h-4);
    }else MZ_DrawFallback(x+4,y+4,w-8,art_h-4);
    PrintFormat(12,focused?0xFFFFFFFF:0xD6D8DFFF,
        x+6,y+h-25,"%.20s",name);
    if(g && id[0] && MZ5_ListHas(mz5_favorites,mz5_favorites_n,id))
        GRRLIB_Rectangle(x+w-15,y+6,8,8,0xD0A4DFFF,true);
}
static void MZ7_DrawHome(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,pos=ctx->games.posX+ctx->games.scrollX,i,focus=0;
    const char *name="Nenhum jogo";
    MZ7_Load();
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    if(n)name=ctx->games.gi[ids[focus]].Name;
    MZ5_Frame("INICIO");
    PrintFormat(20,0xF5F5F7FF,34,88,"%.43s",name?name:"Jogo");
    if(n){
        char id[7]={0};
        MZ_Id(&ctx->games.gi[ids[focus]],id);
        PrintFormat(12,0xAEB3BEFF,35,122,
            "GAMECUBE  |  %.6s  |  %d de %d",id,focus+1,n);
    }
    for(i=-1;i<=1;i++){
        int ordinal=focus+i,idx,x=70+(i+1)*175;
        int y=i?171:157, h=i?208:232;
        if(ordinal<0||ordinal>=n)continue;
        idx=ids[ordinal];
        MZ7_DrawCoverCard(&ctx->games.gi[idx],i+1,
            x,y,149,h,i==0);
    }
    if(!n)PrintFormat(15,0xB8BDC9FF,95,228,
        "Nenhum jogo encontrado. Verifique /games.");
    GRRLIB_Rectangle(26,409,588,30,0x30343BFF,true);
    MZ7_Icon(0,42,413,21);
    PrintFormat(12,0xEAEAF0FF,70,417,"Inicio");
    MZ7_Icon(1,207,413,21);
    PrintFormat(12,0xB3B9C5FF,238,417,"Biblioteca");
    MZ7_Icon(2,391,413,21);
    PrintFormat(12,0xB3B9C5FF,420,417,"Favoritos");
    MZ7_Icon(3,541,413,21);
    MZ7_FooterControls();
}
static void MZ5_DrawLibrary(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,focus=0,first,visible=0;
    int pos=ctx->games.posX+ctx->games.scrollX;
    int cols,per;
    MZ7_Load();
    if(!mz7_view&&!mz6_nav_area){
        MZ7_DrawHome(ctx);
        return;
    }
    cols=mz7_columns;
    per=2*cols;
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    first=(focus/per)*per;
    MZ5_Frame("BIBLIOTECA");
    MZ6_Panel(20,80,123,350,false);
    {
        static const char *const labels[]={
            "Todos","Favoritos","Recentes","Colecoes",
            "USB / SD","Capas","Saves","Opcoes"
        };
        int k;
        for(k=0;k<8;k++){
            int selected=(mz6_nav_area&&mz6_nav_item==k);
            int filter=(k==0&&mz5_filter==0)||
                (k==1&&mz5_filter==1)||(k==2&&mz5_filter==2)||
                (k==3&&mz5_filter>=3);
            MZ6_Pill(25,95+39*k,112,30,labels[k],selected||filter);
        }
    }
    GRRLIB_Rectangle(154,80,463,31,0x31353CFF,true);
    PrintFormat(13,0xF0F1F3FF,165,88,"%.28s",
        mz5_query[0]?mz5_query:"JOGOS INSTALADOS");
    PrintFormat(12,0xB8BDC9FF,558,88,"%d/%d",n?focus+1:0,n);
    for(i=first;i<n&&i<first+per;i++){
        int slot=i-first,w=(cols==3)?144:107;
        int x=158+(slot%cols)*((cols==3)?154:115);
        int y=120+(slot/cols)*159;
        MZ7_DrawCoverCard(&ctx->games.gi[ids[i]],slot,x,y,w,141,
            ids[i]==pos);
        visible++;
    }
    if(!visible)PrintFormat(15,0xADB1BDFF,168,223,
        "Nenhum jogo nesta categoria.");
    MZ7_FooterControls();
}
"""
s=segment(s,"static void MZ5_DrawLibrary(MenuCtx *ctx)", "static void MZ5_ScreenMessage(",library)

# Modern per-game menu: A on cover now boots directly; X opens this menu.
detail=r"""
static void MZ5_GamePrefsMenu(const gameinfo *g);
static void MZ5_SavesMenu(const gameinfo *g);
static void MZ7_CheatsMenu(const gameinfo *g);
static bool MZ5_Details(const gameinfo *g)
{
    char id[7]={0},name[128]={0};
    int focus=0;
    static const char *titles[]={"JOGAR","TRAPACAS",
        "CONFIG. JOGO","SAVES","FAVORITO"};
    MZ5_Init();MZ_Id(g,id);MZ5_GetTitle(g,name,sizeof(name));
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    mz5_detail_cover=MZ_LoadCover(g);
    for(;;){
        int i;
        MZ5_Frame("OPCOES DO JOGO");
        MZ5_DetailArt(g);
        PrintFormat(19,0xFFFFFFFF,40,105,"%.29s",name);
        PrintFormat(13,0xD6D7DEFF,40,151,
            "Game ID: %.6s   |   Armazenamento: %s",id,UseSD?"SD":"USB");
        PrintFormat(12,0xB8BDC9FF,40,203,
            "Use o direcional e escolha uma acao.");
        MZ6_Panel(25,292,591,87,false);
        for(i=0;i<5;i++)
            MZ6_Pill(35+i*116,311,108,49,titles[i],i==focus);
        PrintFormat(12,0xADB3C0FF,31,405,
            "Informacoes basicas por Game ID; MD5 nao e obrigatorio.");
        MZ5_RenderFooter("A Selecionar  B Voltar  ESQ/DIR Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Left(0))focus=(focus+4)%5;
        if(FPAD_Right(0))focus=(focus+1)%5;
        if(FPAD_OK(0)){
            if(focus==0){
                if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
                if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
                return true;
            }
            if(focus==1)MZ7_CheatsMenu(g);
            if(focus==2)MZ5_GamePrefsMenu(g);
            if(focus==3)MZ5_SavesMenu(g);
            if(focus==4)MZ5_Favorite(g);
        }
    }
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    return false;
}
"""
s=segment(s,"static void MZ5_GamePrefsMenu(const gameinfo *g);",
          "/* Per-game preferences use separate files;",detail)

# Introduce safe local cheats panel and pad selector before main settings menu.
helpers=r"""
static void MZ7_CheatsMenu(const gameinfo *g)
{
    char id[7]={0},path[192],status[80]="";
    int focus=0;FIL f;bool exists=false;
    MZ5_Profile cfg;
    if(!MZ_Id(g,id))return;
    MZ5_ReadProfile(g,&cfg);
    for(;;){
        snprintf(path,sizeof(path),"%s:/codes/%s.gct",GetRootDevice(),id);
        exists=(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK);
        if(exists)f_close(&f);
        MZ5_Frame("TRAPACAS");
        PrintFormat(17,0xFFFFFFFF,32,92,"%.30s",g->Name);
        PrintFormat(13,0xBAC0CAFF,34,125,
            "Game ID: %.6s  |  arquivo: %s",id,exists?"GCT encontrado":"ausente");
        MZ6_Panel(30,166,578,193,false);
        MZ6_Pill(45,184,543,43,"Aplicar trapaças deste jogo",focus==0);
        PrintFormat(12,0xFFFFFFFF,450,196,"%s",
            cfg.values[3]==1?"SIM":cfg.values[3]==2?"NAO":"GLOBAL");
        MZ6_Pill(45,245,543,43,"Verificar codigo local",focus==1);
        MZ6_Pill(45,304,543,43,"Voltar",focus==2);
        PrintFormat(12,0xB7BDC7FF,34,381,
            "Para usar codigos, coloque /codes/%.6s.gct",id);
        PrintFormat(11,0xB7BDC7FF,34,410,"%.77s",status);
        MZ5_RenderFooter("A Escolher   B Voltar   CIMA/BAIXO Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0))focus=(focus+1)%3;
        if(FPAD_Up(0))focus=(focus+2)%3;
        if(FPAD_OK(0)){
            if(focus==2)break;
            if(focus==0){
                cfg.values[3]=(cfg.values[3]+1)%3;
                MZ5_WriteProfile(g,&cfg);
            }else snprintf(status,sizeof(status),"%s",
                exists?"GCT presente; confira compatibilidade com a revisao.":
                       "GCT ausente. Download online ainda nao integrado.");
        }
    }
}
static void MZ7_ProfileMenu(void)
{
    static const char *names[]={
        "GameCube","PlayStation","Xbox","Nintendo Switch","Generico"
    };
    int focus=mz7_pad,i;
    for(;;){
        MZ5_Frame("PERFIL VISUAL DO CONTROLE");
        PrintFormat(14,0xBFC5D0FF,30,82,
            "Altera os icones, sem modificar o HID .ini");
        for(i=0;i<5;i++)
            MZ6_Pill(37,116+i*57,566,47,names[i],focus==i);
        MZ5_RenderFooter("A Selecionar   B Voltar   D-PAD Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0))focus=(focus+1)%5;
        if(FPAD_Up(0))focus=(focus+4)%5;
        if(FPAD_OK(0)){
            mz7_pad=focus;MZ7_Save();break;
        }
    }
}
static void MZ7_ViewMenu(void)
{
    int focus=mz7_view;
    for(;;){
        MZ5_Frame("VISUALIZACAO");
        MZ6_Pill(40,155,560,70,"Inicio - capas grandes",focus==0);
        MZ6_Pill(40,255,560,70,"Biblioteca - grade e filtros",focus==1);
        MZ5_RenderFooter("A Definir   B Voltar   CIMA/BAIXO Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0)||FPAD_Down(0))focus^=1;
        if(FPAD_OK(0)){mz7_view=focus;MZ7_Save();MZ_ReleaseTextures();break;}
    }
}
static void MZ7_ColumnsMenu(void)
{
    int focus=(mz7_columns==4);
    for(;;){
        MZ5_Frame("COLUNAS DA BIBLIOTECA");
        MZ6_Pill(40,161,560,70,"3 colunas - capas maiores",focus==0);
        MZ6_Pill(40,268,560,70,"4 colunas - mais jogos",focus==1);
        MZ5_RenderFooter("A Salvar   B Voltar   CIMA/BAIXO Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0)||FPAD_Down(0))focus^=1;
        if(FPAD_OK(0)){
            mz7_columns=focus?4:3;MZ7_Save();
            MZ_ReleaseTextures();break;
        }
    }
}
static bool MZ7_DownloadCoverFull(const gameinfo *g)
{
    char id[7],url[200],dir[140],path[190];int i;
    FIL f;UINT written=0;u8 *data=NULL;
    unsigned int code=0,bytes=0;
    static const char *regions[]={"US","EN","JA","PT"};
    if(!MZ_Id(g,id))return false;
    snprintf(dir,sizeof(dir),"%s:/apps/MaizoNintendont/coverfull",GetRootDevice());
    MZ5_Dir();f_mkdir_char(dir);
    snprintf(path,sizeof(path),"%s/%s.png",dir,id);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        f_close(&f);return true;
    }
    for(i=0;i<4;i++){
        data=NULL;code=bytes=0;
        snprintf(url,sizeof(url),
           "https://art.gametdb.com/wii/coverfull/%s/%s.png",regions[i],id);
        if(!http_request(url,1024u*1024u))continue;
        if(!http_get_result(&code,&data,&bytes)){
            if(data)free(data);continue;
        }
        if(code!=200||!data||bytes<24||bytes>1024u*1024u||
           memcmp(data,"\x89PNG\r\n\x1a\n",8)){
            if(data)free(data);continue;
        }
        if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK){
            free(data);return false;
        }
        {
            FRESULT res=f_write(&f,data,bytes,&written);
            f_close(&f);free(data);
            return res==FR_OK&&written==bytes;
        }
    }
    return false;
}
static void MZ7_ArtMenu(const gameinfo *games,int count)
{
    /* Proven GameTDB endpoints only: main and full cover. Remaining
     * media types stay visible, but are deliberately not downloaded
     * without a verified, licensed source. */
    static const char *labels[]={"Capa principal","Capa completa",
        "Banner (extraido do jogo)","Fundo (fonte indisponivel)",
        "Fotos de gameplay (indisponivel)","Logo (fonte indisponivel)",
        "Baixar arquivos ausentes","Voltar"};
    int opts[2]={1,0},focus=0,i;
    char status[110]="";
    for(;;){
        MZ5_Frame("GERENCIADOR DE IMAGENS");
        for(i=0;i<8;i++){
            int y=91+i*42;
            MZ6_Pill(30,y,575,36,labels[i],focus==i);
            if(i<2)PrintFormat(12,0xFFFFFFEE,534,y+10,
                "%s",opts[i]?"SIM":"NAO");
        }
        PrintFormat(11,0xCFD3DBFF,33,427,"%.88s",status);
        MZ5_RenderFooter("A Escolher  B Voltar / Cancelar  D-PAD Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))focus=(focus+7)%8;
        if(FPAD_Down(0))focus=(focus+1)%8;
        if(!FPAD_OK(0))continue;
        if(focus==7)break;
        if(focus<2){opts[focus]^=1;continue;}
        if(focus>=2&&focus<=5){
            snprintf(status,sizeof(status),
               "Sem fonte online verificada para este tipo de imagem.");
            continue;
        }
        if(!opts[0]&&!opts[1]){
            snprintf(status,sizeof(status),"Selecione pelo menos um tipo.");continue;
        }
        if(net_init()<0){
            snprintf(status,sizeof(status),"Rede indisponivel.");continue;
        }
        ssl_init();
        {
            int good=0,fail=0,cancel=0;
            for(i=0;i<count;i++){
                int j;
                char id[7]={0};
                if(!MZ_Id(&games[i],id))continue;
                for(j=0;j<2;j++){
                    bool result=false;
                    if(!opts[j])continue;
                    snprintf(status,sizeof(status),
                        "%s: %.33s (%d/%d)",j?"Completa":"Principal",
                        games[i].Name?games[i].Name:"Jogo",i+1,count);
                    MZ5_Frame("BAIXANDO IMAGENS");
                    PrintFormat(16,0xFFFFFFFF,34,166,"%.76s",status);
                    PrintFormat(12,0xC5C9D3FF,34,224,
                        "B cancela apos a transferencia atual.");
                    MZ5_RenderFooter("B Cancelar downloads");
                    GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();
                    FPAD_Update();
                    if(FPAD_Cancel(0)||FPAD_Start(0)){cancel=1;break;}
                    if(j==0){
                        if(MZ_HaveCover(&games[i]))result=true;
                        else result=MZ_DownloadCover(&games[i]);
                    }else result=MZ7_DownloadCoverFull(&games[i]);
                    if(result)good++;else fail++;
                    FPAD_Update();
                    if(FPAD_Cancel(0)||FPAD_Start(0)){cancel=1;break;}
                }
                if(cancel)break;
            }
            snprintf(status,sizeof(status),
                "%s: %d obtidas/presentes, %d falhas.",
                cancel?"Interrompido":"Concluido",good,fail);
        }
        net_deinit();MZ_ReleaseTextures();
    }
}
static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)
{
    static const char *groups[]={"BIBLIOTECA","CONTROLES","DOWNLOADS",
       "ARMAZENAMENTO","JOGOS","INTERFACE","AVANCADO"};
    static const char *items[]={
       "Pesquisar","Favoritos","Recentes","Todos os jogos",
       "Favorito deste jogo","Baixar imagens","Baixar metadados",
       "Memory cards","Selecionar USB / SD","Diagnostico HID",
       "Mapeamento dos botoes","Perfil visual do controle",
       "Modo seguro","Idioma / tema original","Colecoes",
       "Inicio ou biblioteca","3 ou 4 colunas",
       "Restaurar visual v0.7","Sair das configuracoes"
    };
    static const u8 groupByItem[]={
        0,0,0,0,4,2,2,4,3,1,1,1,6,5,0,5,5,6,6
    };
    int group=0,focus=0,area=0,i;
    MZ7_Load();
    for(;;){
        int row=0,first=-1;
        MZ5_Frame("CONFIGURACOES");
        MZ6_Panel(17,79,197,351,false);
        MZ6_Panel(224,79,396,351,false);
        for(i=0;i<7;i++)
            MZ6_Pill(25,93+i*45,180,35,groups[i],i==group);
        PrintFormat(14,0xFFFFFFFF,238,90,"%s",groups[group]);
        for(i=0;i<19;i++){
            if(groupByItem[i]!=group)continue;
            if(first<0)first=i;
            MZ6_Pill(235,128+row*49,374,39,items[i],
                area&&i==focus);
            row++;
        }
        MZ5_RenderFooter(area?
            "A Abrir  B Categorias  CIMA/BAIXO Opcoes":
            "A Abrir categoria   B Sair   CIMA/BAIXO");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Start(0))break;
        if(FPAD_Cancel(0)){
            if(area)area=0;else break;
            continue;
        }
        if(!area){
            if(FPAD_Up(0))group=(group+6)%7;
            if(FPAD_Down(0))group=(group+1)%7;
            if(FPAD_Right(0)||FPAD_OK(0)){area=1;focus=first;}
            continue;
        }
        if(FPAD_Left(0)){area=0;continue;}
        if(FPAD_Up(0)||FPAD_Down(0)){
            int dir=FPAD_Down(0)?1:-1,k=focus;
            do{k=(k+dir+19)%19;}while(groupByItem[k]!=group&&k!=focus);
            focus=k;
        }
        if(!FPAD_OK(0))continue;
        if(focus==18)break;
        if(focus==0){MZ5_Search();break;}
        if(focus>=1&&focus<=3){
            mz5_filter=focus==1?1:focus==2?2:0;
            MZ_ReleaseTextures();break;
        }
        if(focus==4&&selected>=0&&selected<count)
            MZ5_Favorite(&gi[selected]);
        if(focus==5)MZ7_ArtMenu(gi,count);
        if(focus==6){
            MZ5_ScreenMessage("METADADOS","Consultando GameTDB...");
            GRRLIB_Render();ClearScreen();
            if(!MZ5_MetadataDownload())
                MZ5_Confirm("Falha no download","Dados anteriores mantidos.");
            else MZ5_Confirm("Concluido","Metadados salvos.");
        }
        if(focus==7&&selected>=0&&selected<count)
            MZ5_SavesMenu(&gi[selected]);
        if(focus==8){MZ5_Storage();break;}
        if(focus==9)MZ5_Diagnostics();
        if(focus==10)MZ5_Keymapper();
        if(focus==11)MZ7_ProfileMenu();
        if(focus==12){
            mz5_safe=!mz5_safe;
            if(mz5_safe){mz_cover_enabled=0;MZ_SavePref();MZ_ReleaseTextures();}
            MZ5_SaveDisplay();
        }
        if(focus==13)MZ_OptionsUi(gi,count);
        if(focus==14)MZ5_CollectionMenu(
            selected>=0&&selected<count?&gi[selected]:NULL);
        if(focus==15)MZ7_ViewMenu();
        if(focus==16)MZ7_ColumnsMenu();
        if(focus==17){
            if(MZ5_Confirm("Restaurar visual?","Nao apaga jogos, saves ou HID.")){
                mz7_view=0;mz7_columns=3;mz7_pad=0;
                MZ7_Save();MZ_ReleaseTextures();
            }
        }
    }
}
"""
s=segment(s,"static void MZ5_QuickMenu(",
          "/* Restore the selected original device view",helpers)
# In the 0.6.1 frame, remove inherited CRT side gutters, regardless of old cfg.
assert '"Modo CRT"' not in s[s.index('static void MZ5_QuickMenu('):]
impl.write_text(s)

# Original selected-game startup remains untouched; only how the UI
# requests game selection is changed. X opens per-game actions, A boots.
s=menu.read_text()
start=s.index("static bool UpdateGameSelectMenu(MenuCtx *ctx)\n{")
end=s.index("/**\n * Get a description for the Settings menu.",start)
block=s[start:end]
block=once(block,
    "    if(FPAD_X(0)&&ctx->games.canShowInfo){\n"
    "        ShowGameInfo(&ctx->games.gi[pos]);\n"
    "        ctx->redraw=true;\n"
    "    }",
    "    if(FPAD_X(0)){\n"
    "        if(MZ5_Details(&ctx->games.gi[pos])){\n"
    "            ctx->selected=true;\n"
    "            return true;\n"
    "        }\n"
    "        ctx->redraw=true;\n"
    "    }")
block=once(block,"        if(rank%4==0){",
                "        if(mz7_view==1&&rank%mz7_columns==0){")
block=once(block,
    "    else if(FPAD_Down_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,4);\n"
    "    else if(FPAD_Up_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,-4);",
    "    else if(FPAD_Down_Repeat(ctx)){\n"
    "        if(mz7_view==0)next=MZ5_Navigate(ctx->games.gi,count,pos,1);\n"
    "        else next=MZ5_Navigate(ctx->games.gi,count,pos,mz7_columns);\n"
    "    }\n"
    "    else if(FPAD_Up_Repeat(ctx)){\n"
    "        if(mz7_view==0){\n"
    "            mz6_nav_area=1;ctx->redraw=true;\n"
    "        }else next=MZ5_Navigate(ctx->games.gi,count,pos,-mz7_columns);\n"
    "    }")
block=once(block,
    "    if(FPAD_OK(0)){\n"
    "        if(MZ5_Details(&ctx->games.gi[pos])){\n"
    "            ctx->selected=true;\n"
    "            return true;\n"
    "        }\n"
    "        ctx->redraw=true;\n"
    "    }",
    "    if(FPAD_OK(0)){\n"
    "        ctx->selected=true;\n"
    "        return true;\n"
    "    }")
s=s[:start]+block+s[end:]
# Y changes Home/Library without opening the old settings or cover menu.
# Keep the upstream advanced options action when not in game selection.
s=once(s,
    """        if (FPAD_Y(0)) {
            if(ctx.menuMode == 0) {
                MZ5_QuickMenu(gi,gamecount,ctx.games.posX+ctx.games.scrollX);
                /* New filter might exclude the current game. */
                if(!mz5_refresh) {
                    int idx=MZ5_Navigate(gi,gamecount,
                         ctx.games.posX+ctx.games.scrollX,0);
                    if(idx>=0) {
                        ctx.games.posX=0;
                        ctx.games.scrollX=idx;
                    }
                }
            } else {
                MZ_OptionsUi(gi,gamecount);
            }
            ctx.redraw = true;
        }""",
    """        if (FPAD_Y(0)) {
            if(ctx.menuMode == 0) {
                MZ7_Load();
                mz7_view ^= 1;
                mz6_nav_area=0;
                MZ7_Save();
                MZ_ReleaseTextures();
            } else {
                MZ_OptionsUi(gi,gamecount);
            }
            ctx.redraw = true;
        }""")
menu.write_text(s)
print("Maizo Home v0.7 renderer and menu handlers integrated")
