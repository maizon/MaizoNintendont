#!/usr/bin/env python3
"""MaizoNintendont UI v0.2 enhancement. Applied AFTER v0.1 menu patch.
Only loader/source/menu.c is modified. Original kernel and game boot are untouched.
Fail loudly when upstream code changes.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def one(old,new):
    global s
    n=s.count(old)
    if n!=1:
        raise RuntimeError("Patch anchor mismatch %d: %r" % (n,old[:90]))
    s=s.replace(old,new,1)
def replace_between(start,end,new):
    global s
    a=s.find(start)
    if a<0: raise RuntimeError("missing start: "+start)
    b=s.find(end,a+len(start))
    if b<0: raise RuntimeError("missing end: "+end)
    s=s[:a]+new+s[b:]

# Retain all original 20+ settings handlers, only change how they are drawn.
one('#include "http.h"', '#include "http.h"\n#include "maizo_fallback_png.h"')
one('#define MZ_PAGE     10','#define MZ_PAGE     8')
one('static int mz_cover_enabled = 1;',
    'static int mz_cover_enabled = 1;\n'
    'static int mz_ui_language = 0; /* 0 pt-BR, 1 English, 2 Espanol */\n'
    'static int mz_theme = 0;\n'
    'static int mz_welcomed = 0;\n'
    'static int mz_open_settings = 0;\n'
    'static GRRLIB_texImg *mz_fallback = NULL;')
one('mz_pref_loaded = 0;\n}', 'mz_pref_loaded = 0;\n    mz_welcomed = 0;\n    mz_ui_language = 0;\n    mz_theme = 0;\n}')
one('''        f_close(&f);
    }
}

static void MZ_SavePref(void)''',
'''        f_close(&f);
    }
    /* UI preferences use a separate format; GameCube Language remains in NIN_CFG. */
    snprintf(path,sizeof(path),"%s:/apps/MaizoNintendont/ui.cfg",GetRootDevice());
    if (f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK) {
        char b[8]={0};
        actual=0;
        if (f_read(&f,b,sizeof(b),&actual)==FR_OK && actual==sizeof(b) &&
            memcmp(b,"MZUI",4)==0 && b[4] <= 2 && b[5] <= 1 && b[6] <= 1) {
            mz_ui_language=b[4];
            mz_theme=b[5];
            mz_cover_enabled=b[6];
            mz_welcomed=1;
        }
        f_close(&f);
    }
}

static void MZ_SavePref(void)''')
one('''        f_close(&f);
    }
}

static GRRLIB_texImg *MZ_LoadCover''',
'''        f_close(&f);
    }
    /* Atomic-ish small write, never modifies nincfg.bin. */
    snprintf(path,sizeof(path),"%s:/apps/MaizoNintendont/ui.cfg",GetRootDevice());
    if (f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK) {
        char b[8]={'M','Z','U','I',0,0,0,0};
        b[4]=(char)mz_ui_language;
        b[5]=(char)mz_theme;
        b[6]=(char)mz_cover_enabled;
        actual=0;
        f_write(&f,b,sizeof(b),&actual);
        f_close(&f);
    }
}

static GRRLIB_texImg *MZ_LoadCover''')
# Optional language switch independent from GameCube in-game language.
i=s.index('static void MZ_Backdrop(void)')
s=s[:i]+r'''
static const char *MZ_T(const char *pt,const char *en,const char *es)
{
    return mz_ui_language==1?en:(mz_ui_language==2?es:pt);
}
static const char *MZ_Bool(int on)
{
    return on?MZ_T("Ativado","On","Activo"):MZ_T("Desativado","Off","Desactivado");
}
static void MZ_DrawFallback(int x,int y,int w,int h)
{
    if (!mz_fallback)
        mz_fallback=GRRLIB_LoadTexturePNG(maizo_fallback_png);
    if (mz_fallback)
        GRRLIB_DrawImg(x,y,mz_fallback,0,(f32)w/mz_fallback->w,
            (f32)h/mz_fallback->h,0xFFFFFFFF);
    else
        GRRLIB_Rectangle(x,y,w,h,0x363840FF,true);
}
''' + s[i:]
replace_between('static void MZ_Backdrop(void)\n{','\nstatic void MZ_Header(',r'''static void MZ_Backdrop(void)
{
    int i;
    const u32 base=mz_theme?0x0E1927FF:0x141519FF;
    GRRLIB_Rectangle(0,0,640,480,base,true);
    for(i=0;i<12;++i)
        GRRLIB_Rectangle(0,i*40,640,40,
            mz_theme?RGBA(12+i,24+i,38+i,255):
                     RGBA(19+i,20+i,25+i,255),true);
    GRRLIB_Rectangle(0,0,640,62,0x17191FDB,true);
    GRRLIB_Rectangle(0,61,640,2,0xA68CEEFF,true);
    GRRLIB_Rectangle(0,442,640,38,0x17191FFF,true);
    GRRLIB_Rectangle(0,442,640,1,0x34363FFF,true);
}
''')
replace_between('static void MZ_Header(const char *page)\n{','\nstatic void MZ_DrawDevice(',r'''static void MZ_Header(const char *page)
{
    GRRLIB_Rectangle(19,15,29,28,0xA68CEEFF,true);
    GRRLIB_Rectangle(24,20,19,18,0x17191FFF,true);
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,58,18,"MaizoNintendont");
    PrintFormat(MENU_SIZE,MZ_MUTED,271,21,"%.26s",page);
    PrintFormat(MENU_SIZE,MZ_ACCENT,545,21,"%s",UseSD?"SD":"USB");
}
''')
replace_between('static void MZ_DrawDevice(bool sd)\n{','\nstatic void MZ_DrawLibrary(',r'''static void MZ_DrawDevice(bool sd)
{
    MZ_LoadPref();
    MZ_Backdrop();
    MZ_Header(MZ_T("ARMAZENAMENTO","STORAGE","ALMACENAMIENTO"));
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,53,97,"%s",
        MZ_T("Onde estao seus jogos?","Where are your games?",
             "Donde estan tus juegos?"));
    PrintFormat(MENU_SIZE,MZ_MUTED,54,128,"%s",
        MZ_T("Escolha a unidade para continuar.",
             "Choose a device to continue.",
             "Elija una unidad para continuar."));
    GRRLIB_Rectangle(52,180,254,174,sd?MZ_ACCENT:MZ_PANEL,true);
    GRRLIB_Rectangle(57,185,244,164,MZ_CARD,true);
    GRRLIB_Rectangle(334,180,254,174,!sd?MZ_ACCENT:MZ_PANEL,true);
    GRRLIB_Rectangle(339,185,244,164,MZ_CARD,true);
    GRRLIB_Rectangle(136,204,80,44,0x4B4C57FF,true);
    GRRLIB_Rectangle(145,210,62,32,0xBFB3DDFF,true);
    GRRLIB_Rectangle(417,203,84,37,0x4B4C57FF,true);
    GRRLIB_Rectangle(421,207,76,29,0xA59BB9FF,true);
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,163,269,"SD");
    PrintFormat(MENU_SIZE,MZ_MUTED,117,305,"Cartao / SD Card");
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,437,269,"USB");
    PrintFormat(MENU_SIZE,MZ_MUTED,392,305,"USB Storage");
    PrintFormat(MENU_SIZE,MZ_TEXT,24,454,
        "A %s   D-PAD %s   START %s",
        MZ_T("Selecionar","Select","Elegir"),
        MZ_T("Alternar","Change","Cambiar"),
        MZ_T("Sair","Exit","Salir"));
}
''')
replace_between('static void MZ_DrawLibrary(MenuCtx *ctx)\n{','\nstatic void MZ_DrawCoverMenu(',r'''static void MZ_DrawLibrary(MenuCtx *ctx)
{
    int selected,count,page,j;
    MZ_LoadPref();
    MZ_Backdrop();
    MZ_Header(MZ_T("BIBLIOTECA","LIBRARY","BIBLIOTECA"));
    selected=ctx->games.posX+ctx->games.scrollX;
    count=ctx->games.gamecount;
    if (selected<0 || selected>=count) selected=0;
    page=(selected/MZ_PAGE)*MZ_PAGE;
    GRRLIB_Rectangle(15,76,133,354,0x1D1F27FF,true);
    GRRLIB_Rectangle(15,76,3,354,MZ_ACCENT,true);
    PrintFormat(MENU_SIZE,MZ_TEXT,28,97,"%s",
        MZ_T("Biblioteca","Library","Biblioteca"));
    GRRLIB_Rectangle(24,129,114,34,0x353342FF,true);
    PrintFormat(MENU_SIZE,MZ_TEXT,30,137,"%s (%d)",
        MZ_T("Todos","All","Todos"),count);
    PrintFormat(MENU_SIZE,MZ_MUTED,28,188,"GameCube");
    PrintFormat(MENU_SIZE,MZ_MUTED,28,225,"USB / SD");
    PrintFormat(MENU_SIZE,MZ_MUTED,28,274,"%s",
        MZ_T("Capas locais","Local covers","Caratulas"));
    GRRLIB_Rectangle(161,77,460,30,0x1D1F27FF,true);
    PrintFormat(MENU_SIZE,MZ_TEXT,175,84,"%s",
        MZ_T("JOGOS INSTALADOS","INSTALLED GAMES","JUEGOS INSTALADOS"));
    PrintFormat(MENU_SIZE,MZ_MUTED,542,85,"%d/%d",count?selected+1:0,count);
    if (!count)
        PrintFormat(MENU_SIZE,MZ_MUTED,200,219,"%s",
            MZ_T("Nenhum jogo na pasta /games",
                 "No games in /games",
                 "No hay juegos en /games"));
    for(j=0;j<MZ_PAGE && page+j<count;++j) {
        const gameinfo *g=&ctx->games.gi[page+j];
        char id[7],label[22];
        int x=164+(j%4)*115,y=116+(j/4)*158;
        bool focus=(page+j==selected);
        GRRLIB_Rectangle(x-2,y-2,113,150,focus?MZ_ACCENT:0x2B2D35FF,true);
        GRRLIB_Rectangle(x,y,109,146,0x292B32FF,true);
        if (mz_cover_enabled && MZ_Id(g,id)) {
            if (strcmp(mz_texid[j],id)) {
                if (mz_tex[j]) GRRLIB_FreeTexture(mz_tex[j]);
                mz_tex[j]=MZ_LoadCover(g);
                memcpy(mz_texid[j],id,7);
            }
            if (mz_tex[j])
                GRRLIB_DrawImg(x+3,y+3,mz_tex[j],0,
                    103.0f/mz_tex[j]->w,113.0f/mz_tex[j]->h,0xFFFFFFFF);
            else
                MZ_DrawFallback(x+3,y+3,103,113);
        } else {
            MZ_DrawFallback(x+3,y+3,103,113);
        }
        snprintf(label,sizeof(label),"%.16s",g->Name?g->Name:"Jogo");
        PrintFormat(13,MZ_TEXT,x+4,y+123,"%s",label);
    }
    PrintFormat(13,MZ_TEXT,16,455,
        "A %s   B %s   X %s   Y %s   START SD/USB",
        MZ_T("Jogar","Play","Jugar"),
        MZ_T("Opcoes","Options","Opciones"),
        MZ_T("Info","Info","Info"),
        MZ_T("Capas","Covers","Caratulas"));
}
''')
# settings screen: all original settings, with original handlers and ranges untouched.
new_settings=r'''
static const char *mz_setting_pt[20]={
    "Cheats","Depurador","Esperar depurador","Memory Card virtual",
    "Caminho de cheats","Widescreen forcado","Progressivo forcado",
    "Inicializacao automatica","Velocidade de leitura","OSReport",
    "Wii U widescreen","LED do drive","Registro de log",
    "Maximo de controles","Idioma dos jogos","Modo de video",
    "Padrao de video","Blocos do Memory Card","Memory Card compartilhado",
    "Controle nativo"
};
static const char *mz_setting_es[20]={
    "Trucos","Depurador","Esperar depurador","Memory Card virtual",
    "Ruta de trucos","Pantalla ancha","Progresivo forzado",
    "Inicio automatico","Velocidad de lectura","OSReport",
    "Wii U ancho","LED de unidad","Registro",
    "Mandos maximos","Idioma de juegos","Modo de video",
    "Sistema de video","Bloques de Memory Card","Memory Card compartido",
    "Control nativo"
};
static const char *mz_advanced_pt[10]={
    "Largura do video","Posicao da tela","Patch PAL50",
    "Modo Triforce Arcade","Vibracao Classic Controller","Pular IPL",
    "Emular BBA","Perfil de rede","Slot do Wii U GamePad",
    "Hybrid EXI (microfone)"
};
static const char *mz_advanced_es[10]={
    "Ancho de video","Posicion de pantalla","Parche PAL50",
    "Modo Triforce Arcade","Vibracion mando clasico","Saltar IPL",
    "Emular BBA","Perfil de red","Slot Wii U GamePad","Hybrid EXI"
};
static const char *mz_advanced_en[10]={
    "Video Width","Screen Position","Patch PAL50",
    "Triforce Arcade Mode","Classic Controller Rumble","Skip IPL",
    "BBA Emulation","Network Profile","Wii U GamePad Slot","Hybrid EXI"
};
static const char *MZ_OptionName(int part,int idx)
{
    if (part==1) {
        if (idx<0 || idx>=10) return "";
        return mz_ui_language==0?mz_advanced_pt[idx]:
               (mz_ui_language==2?mz_advanced_es[idx]:mz_advanced_en[idx]);
    }
    if(idx<0 || idx>=NIN_SETTINGS_LAST) return "";
    if(mz_ui_language==0) return mz_setting_pt[idx];
    if(mz_ui_language==2) return mz_setting_es[idx];
    return OptionStrings[idx];
}
static void MZ_Value(int part,int idx,char *out,size_t n)
{
    unsigned int v;
    if(part==0) {
        if(idx<NIN_CFG_BIT_LAST) {
            v=idx==NIN_CFG_BIT_USB?NIN_CFG_WIIU_WIDE:(1u<<idx);
            snprintf(out,n,"%s",MZ_Bool((ncfg->Config&v)!=0));
            return;
        }
        switch(idx) {
        case NIN_SETTINGS_MAX_PADS:
            snprintf(out,n,"%u",ncfg->MaxPads);return;
        case NIN_SETTINGS_LANGUAGE:
            snprintf(out,n,"%s",ncfg->Language==(unsigned int)-1?"Auto":
                ncfg->Language<6?LanguageStrings[ncfg->Language]:"Auto");return;
        case NIN_SETTINGS_VIDEO:
            v=ncfg->VideoMode & NIN_VID_MASK;
            snprintf(out,n,"%s",v==NIN_VID_AUTO?"Auto":
                v==NIN_VID_FORCE?"Force":
                v==(NIN_VID_FORCE|NIN_VID_FORCE_DF)?"Force DF":"None");return;
        case NIN_SETTINGS_VIDEOMODE:
            v=ncfg->VideoMode & NIN_VID_FORCE_MASK;
            snprintf(out,n,"%s",v==NIN_VID_FORCE_MPAL?"MPAL":
                 v==NIN_VID_FORCE_PAL60?"PAL60":
                 v==NIN_VID_FORCE_NTSC?"NTSC":"PAL50");return;
        case NIN_SETTINGS_MEMCARDBLOCKS:
            v=ncfg->MemCardBlocks<=MEM_CARD_MAX?ncfg->MemCardBlocks:0;
            snprintf(out,n,"%u",MEM_CARD_BLOCKS(v));return;
        case NIN_SETTINGS_MEMCARDMULTI:
            snprintf(out,n,"%s",MZ_Bool(ncfg->Config&NIN_CFG_MC_MULTI));return;
        case NIN_SETTINGS_NATIVE_SI:
            snprintf(out,n,"%s",MZ_Bool(ncfg->Config&NIN_CFG_NATIVE_SI));return;
        default: break;
        }
    } else switch(idx) {
    case 0:
        if(ncfg->VideoScale<40 || ncfg->VideoScale>120)
            snprintf(out,n,"Auto");
        else snprintf(out,n,"%u",(unsigned int)(ncfg->VideoScale+600));return;
    case 1: snprintf(out,n,"%d",(int)ncfg->VideoOffset);return;
    case 2: v=ncfg->VideoMode&NIN_VID_PATCH_PAL50;break;
    case 3: v=ncfg->Config&NIN_CFG_ARCADE_MODE;break;
    case 4: v=ncfg->Config&NIN_CFG_CC_RUMBLE;break;
    case 5: v=ncfg->Config&NIN_CFG_SKIP_IPL;break;
    case 6: v=ncfg->Config&NIN_CFG_BBA_EMU;break;
    case 7: snprintf(out,n,"%u",ncfg->NetworkProfile);return;
    case 8:
        snprintf(out,n,"%s",ncfg->WiiUGamepadSlot>=NIN_CFG_MAXPAD?
             "None":"Active");return;
    case 9: v=ncfg->Config&NIN_CFG_HYBRID_EXI;break;
    default:v=0;break;
    }
    snprintf(out,n,"%s",MZ_Bool(v!=0));
}
static void MZ_DrawSettings(MenuCtx *ctx)
{
    const int part=(int)ctx->settings.settingPart;
    int selected=ctx->settings.posX;
    int count=part==0?NIN_SETTINGS_LAST:10;
    int first=selected>=0?(selected/8)*8:0;
    int i;
    char value[50];
    MZ_Backdrop();
    MZ_Header(MZ_T("CONFIGURACOES","SETTINGS","CONFIGURACION"));
    GRRLIB_Rectangle(15,78,130,350,0x1E2027FF,true);
    GRRLIB_Rectangle(25,117,108,33,part==0?0x494052FF:0x292B32FF,true);
    GRRLIB_Rectangle(25,159,108,33,part==1?0x494052FF:0x292B32FF,true);
    PrintFormat(14,MZ_TEXT,31,124,"%s",MZ_T("Geral","General","General"));
    PrintFormat(14,MZ_TEXT,31,166,"%s",MZ_T("Avancado","Advanced","Avanzado"));
    PrintFormat(12,MZ_MUTED,26,253,"%s",
        MZ_T("A: alterar","A: change","A: cambiar"));
    PrintFormat(12,MZ_MUTED,26,273,"%s",
        MZ_T("D-PAD: navegar","D-PAD: move","D-PAD: mover"));
    PrintFormat(12,MZ_MUTED,26,295,"%s",
        MZ_T("Y: interface","Y: interface","Y: interfaz"));
    PrintFormat(12,MZ_MUTED,26,317,"%s",
        MZ_T("X: atualizar","X: update","X: actualizar"));
    GRRLIB_Rectangle(155,78,468,350,0x1E2027FF,true);
    PrintFormat(14,MZ_TEXT,172,89,"%s",
        part==0?MZ_T("OPCOES DO NINTENDONT","NINTENDONT OPTIONS",
                       "OPCIONES NINTENDONT"):
                MZ_T("OPCOES AVANCADAS","ADVANCED OPTIONS","OPCIONES AVANZADAS"));
    for(i=first;i<count && i<first+8;++i) {
        int y=118+(i-first)*37;
        int active=(i==selected);
        GRRLIB_Rectangle(167,y,445,33,active?0x484052FF:0x292B33FF,true);
        MZ_Value(part,i,value,sizeof(value));
        PrintFormat(13,MZ_TEXT,175,y+7,"%.25s",MZ_OptionName(part,i));
        PrintFormat(12,active?MZ_ACCENT:MZ_MUTED,453,y+8,"%.18s",value);
    }
    PrintFormat(12,MZ_MUTED,290,417,"%d/%d",selected+1,count);
    PrintFormat(12,MZ_TEXT,16,456,
        "A %s   B %s   Y %s   X %s",
        MZ_T("Alterar","Change","Cambiar"),
        MZ_T("Biblioteca","Library","Biblioteca"),
        MZ_T("Interface","Interface","Interfaz"),
        MZ_T("Atualizar*","Update*","Actualizar*"));
}
'''
s=s.replace('static void MZ_DrawCoverMenu(',new_settings+'\nstatic void MZ_DrawCoverMenu(',1)

# Enhance cover manager translated options and live count.
old_start='static void MZ_DrawCoverMenu(const char *status, int focus)\n{'
old_end='\nstatic void MZ_CoverMenu('
replace_between(old_start,old_end,r'''static void MZ_DrawCoverMenu(const char *status, int focus)
{
    MZ_Backdrop();
    MZ_Header(MZ_T("CAPAS","COVERS","CARATULAS"));
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,31,88,"%s",
        MZ_T("Gerenciador de capas","Cover Manager","Gestor de caratulas"));
    PrintFormat(MENU_SIZE,MZ_MUTED,31,121,"GameTDB  |  %s",
        MZ_T("Salvas no dispositivo selecionado",
             "Stored on selected device","Guardadas en unidad"));
    GRRLIB_Rectangle(28,157,584,53,focus==0?0x50435FFF:MZ_PANEL,true);
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,47,172,"%s: %s",
        MZ_T("Exibir capas","Show covers","Mostrar caratulas"),
        MZ_Bool(mz_cover_enabled));
    GRRLIB_Rectangle(28,219,584,53,focus==1?0x50435FFF:MZ_PANEL,true);
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,47,235,"%s",
        MZ_T("Procurar / baixar capas ausentes",
             "Find / download missing covers","Buscar / bajar caratulas"));
    GRRLIB_Rectangle(28,281,584,53,focus==2?0x50435FFF:MZ_PANEL,true);
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,47,297,"%s",
        MZ_T("Voltar","Back","Volver"));
    PrintFormat(MENU_SIZE,MZ_ACCENT,30,372,"%s",status?status:"");
    PrintFormat(MENU_SIZE,MZ_TEXT,19,456,
        "A %s     B %s     D-PAD %s",
        MZ_T("Confirmar","Confirm","Confirmar"),
        MZ_T("Voltar","Back","Volver"),
        MZ_T("Navegar","Navigate","Navegar"));
}
''')

# Ensure a first-run welcome screen, skip works and never changes NIN_CFG.
wizard=r'''
static void MZ_DrawWelcome(int step)
{
    MZ_Backdrop();
    MZ_Header(MZ_T("BEM-VINDO","WELCOME","BIENVENIDO"));
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,45,90,"%s",
        MZ_T("Configure sua experiencia","Set up your experience",
             "Configura tu experiencia"));
    PrintFormat(MENU_SIZE,MZ_MUTED,45,122,"%s",
        MZ_T("Tudo pode ser alterado depois. Nenhum ajuste do jogo muda.",
             "Everything can be changed later. Game settings stay intact.",
             "Puedes cambiarlo despues. Los ajustes del juego no cambian."));
    GRRLIB_Rectangle(44,172,550,177,0x272934FF,true);
    if (step==0) {
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,73,197,"%s",
            MZ_T("Bem-vindo ao MaizoNintendont",
                 "Welcome to MaizoNintendont",
                 "Bienvenido a MaizoNintendont"));
        PrintFormat(MENU_SIZE,MZ_MUTED,73,248,"%s",
            MZ_T("A sua biblioteca GameCube de um jeito novo.",
                 "A new home for your GameCube library.",
                 "Tu biblioteca GameCube de una forma nueva."));
        PrintFormat(MENU_SIZE,MZ_ACCENT,73,307,"%s",
            MZ_T("A: Iniciar configuracao","A: Start setup",
                 "A: Iniciar configuracion"));
    } else if (step==1) {
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,72,198,"%s",
            MZ_T("Idioma da interface","Interface language",
                 "Idioma de la interfaz"));
        PrintFormat(DEFAULT_SIZE,MZ_ACCENT,72,261,"%s",
            mz_ui_language==0?"< Portugues (Brasil) >":
            mz_ui_language==1?"< English >":"< Espanol >");
        PrintFormat(MENU_SIZE,MZ_MUTED,72,318,"D-PAD: < >");
    } else if(step==2) {
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,72,198,"%s",
            MZ_T("Exibir capas dos jogos?","Show game covers?",
                 "Mostrar caratulas?"));
        PrintFormat(DEFAULT_SIZE,MZ_ACCENT,72,268,"< %s >",
            MZ_Bool(mz_cover_enabled));
        PrintFormat(MENU_SIZE,MZ_MUTED,72,315,"%s",
            MZ_T("O download sera manual, nas opcoes de capas.",
                 "Downloads are manual in Cover Options.",
                 "La descarga es manual en Opciones."));
    } else if(step==3) {
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,72,193,"%s",
            MZ_T("Preferencias dos jogos","Game preferences","Preferencias de juegos"));
        PrintFormat(DEFAULT_SIZE,MZ_ACCENT,72,252,"%s",
            mz_open_settings?
            MZ_T("< Personalizar depois >","< Open original settings >",
                 "< Configurar manualmente >"):
            MZ_T("< Manter configuracoes >","< Keep current settings >",
                 "< Conservar opciones >"));
        PrintFormat(MENU_SIZE,MZ_MUTED,72,308,"%s",
            MZ_T("Nenhum ajuste original sera alterado automaticamente.",
                 "Original options stay intact unless you change them.",
                 "Nada cambia automaticamente."));
    } else if(step==4) {
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,72,203,"%s",
            MZ_T("Pronto para jogar!","Ready to play!",
                 "Listo para jugar!"));
        PrintFormat(MENU_SIZE,MZ_MUTED,72,267,"%s",
            MZ_T("As configuracoes originais foram preservadas.",
                 "Original Nintendont settings remain unchanged.",
                 "Se conservaron las opciones de Nintendont."));
    }
    PrintFormat(MENU_SIZE,MZ_TEXT,26,457,"A %s     B %s",
        MZ_T("Continuar","Continue","Continuar"),
        MZ_T("Pular","Skip","Saltar"));
}
static void MZ_Welcome(void)
{
    int step=0;
    MZ_LoadPref();
    if(mz_welcomed) return;
    for(;;) {
        MZ_DrawWelcome(step);
        GRRLIB_Render();
        ClearScreen();
        VIDEO_WaitVSync();
        FPAD_Update();
        if(Shutdown) LoaderShutdown();
        if(FPAD_Cancel(0) || FPAD_Start(0)) {mz_open_settings=0;break;}
        if(step==1 && (FPAD_Left(0)||FPAD_Right(0))) {
            mz_ui_language=(mz_ui_language+1)%3;
        } else if(step==2 && (FPAD_Left(0)||FPAD_Right(0))) {
            mz_cover_enabled=!mz_cover_enabled;
        } else if(step==3 && (FPAD_Left(0)||FPAD_Right(0))) {
            mz_open_settings=!mz_open_settings;
        } else if (FPAD_OK(0)) {
            if(++step>4) break;
        }
    }
    mz_welcomed=1;
    MZ_SavePref();
}
static void MZ_OptionsUi(const gameinfo *games,int count)
{
    int focus=0;
    int i;
    for(;;) {
        MZ_Backdrop();
        MZ_Header(MZ_T("INTERFACE","INTERFACE","INTERFAZ"));
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,43,81,"%s",
            MZ_T("Preferencias da interface","Interface preferences",
                 "Preferencias de interfaz"));
        for(i=0;i<5;++i) {
            char title[128]="";
            int y=140+i*51;
            if(i==0) snprintf(title,sizeof(title),"%s: %s",
                MZ_T("Idioma","Language","Idioma"),
                mz_ui_language==0?"Portugues":mz_ui_language==1?"English":"Espanol");
            if(i==1) snprintf(title,sizeof(title),"%s: %s",
                MZ_T("Tema","Theme","Tema"),
                mz_theme?MZ_T("Azul noturno","Midnight blue","Azul noche"):
                MZ_T("Grafite","Graphite","Grafito"));
            if(i==2) snprintf(title,sizeof(title),"%s: %s",
                MZ_T("Capas","Covers","Caratulas"),
                MZ_Bool(mz_cover_enabled));
            if(i==3) snprintf(title,sizeof(title),"%s",
                MZ_T("Procurar e baixar capas","Search and download covers",
                     "Buscar y descargar caratulas"));
            if(i==4) snprintf(title,sizeof(title),"%s",
                MZ_T("Voltar","Back","Volver"));
            GRRLIB_Rectangle(39,y,560,45,i==focus?0x50435FFF:MZ_PANEL,true);
            PrintFormat(DEFAULT_SIZE,MZ_TEXT,53,y+11,"%.49s",title);
        }
        PrintFormat(MENU_SIZE,MZ_TEXT,22,455,"A %s    B %s",
            MZ_T("Confirmar","Confirm","Confirmar"),
            MZ_T("Voltar","Back","Volver"));
        GRRLIB_Render();
        ClearScreen();
        VIDEO_WaitVSync();
        FPAD_Update();
        if(Shutdown) LoaderShutdown();
        if(FPAD_Cancel(0) || FPAD_Start(0)) break;
        if(FPAD_Down(0)) focus=(focus+1)%5;
        if(FPAD_Up(0)) focus=(focus+4)%5;
        if(FPAD_OK(0)) {
            if(focus==0) mz_ui_language=(mz_ui_language+1)%3;
            if(focus==1) mz_theme=!mz_theme;
            if(focus==2) {mz_cover_enabled=!mz_cover_enabled;MZ_ReleaseTextures();}
            if(focus==3) MZ_CoverMenu(games,count);
            if(focus==4) break;
            MZ_SavePref();
        }
    }
}
'''
# MZ_OptionsUi placed after MZ_CoverMenu (call is available).
marker='/** Key repeat wrapper functions. **/'
one(marker,wizard+'\n'+marker)

# Use real welcome after mounting selected storage and scanning games.
one('devState = LoadGameList(&gi[0], MAX_GAMES, &gamecount);',
    'devState = LoadGameList(&gi[0], MAX_GAMES, &gamecount);\n'
    '\tif (devState != DEV_NO_OPEN) MZ_Welcome();')
one('ctx.menuMode = 0;\t// Start in the games list.',
    'ctx.menuMode = mz_open_settings ? 1 : 0;\t// Wizard selection\n'
    '\tmz_open_settings = 0;')

# Only change how original settings are rendered.
anchor='static bool UpdateSettingsMenu(MenuCtx *ctx)\n{'
a=s.index(anchor)
b=s.index('\n\tif (ctx->redraw)\n\t{\n\t\t// Redraw the settings menu.',a)
c=s.index('\n\treturn false;',b)
s=s[:b]+'\n\tif (ctx->redraw) MZ_DrawSettings(ctx);\n'+s[c:]
# Legacy cursor removal routines draw on top of new UI; drop them only.
# Their rendering is unnecessary because the modern screen redraws the full frame.
for code in ['''\t\tif (ctx->settings.settingPart == 0) {
\t\t\tPrintFormat(MENU_SIZE, BLACK, MENU_POS_X+30, SettingY(ctx->settings.posX), " " );
\t\t} else {
\t\t\tPrintFormat(MENU_SIZE, BLACK, MENU_POS_X+300, SettingY(ctx->settings.posX), " " );
\t\t}
''', '''\t\t\tif (!(ncfg->Config & NIN_CFG_MEMCARDEMU))
\t\t\t{
\t\t\t\tPrintFormat(MENU_SIZE, BLACK, MENU_POS_X + 50, SettingY(NIN_SETTINGS_MEMCARDBLOCKS), "%29s", "");
\t\t\t\tPrintFormat(MENU_SIZE, BLACK, MENU_POS_X + 50, SettingY(NIN_SETTINGS_MEMCARDMULTI), "%29s", "");
\t\t\t}
''']:
    s=s.replace(code,'',2)

# Stop displaying the original settings' header over the new design.
one('''            if (ctx.menuMode != 0) {
                MZ_Header("CONFIGURACOES");
                PrintButtonActions("Armazenamento", "Alterar", "Biblioteca", "Capas");
                PrintDevInfo();
                PrintFormat(MENU_SIZE,MZ_TEXT,18,455,
                    "A Alterar     B Biblioteca     Y Capas     START Armazenamento");
            }''','''            /* Settings are already drawn by MZ_DrawSettings(). */''')
# Route Y depending on settings or library.
one('''\t\tif (FPAD_Y(0)) {
\t\t\tMZ_CoverMenu(gi, gamecount);
\t\t\tctx.redraw = true;
\t\t}''','''        if (FPAD_Y(0)) {
            if(ctx.menuMode == 0) MZ_CoverMenu(gi,gamecount);
            else MZ_OptionsUi(gi,gamecount);
            ctx.redraw = true;
        }''')

# UI state allocations must be torn down when returning to storage select.
one('''\t// Free allocated memory in the game list.
''','''    MZ_ReleaseTextures();
    if (mz_fallback) {
        GRRLIB_FreeTexture(mz_fallback);
        mz_fallback=NULL;
    }
\t// Free allocated memory in the game list.
''')
p.write_text(s)
print("enhance UI v0.2: applied")
