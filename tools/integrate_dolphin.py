#!/usr/bin/env python3
"""Build the exact MaizoNintendont v0.6.1 menu code as an offline Dolphin preview.

Applied ONLY by dolphin-preview Actions, AFTER the normal main v0.6.1 integration.
All real UI draw functions live in the same loader/menu.c translation unit and
are called directly. Storage, updates, save writes, network and kernel launch
are disabled by the preview-only build patch. No Wii-main files are changed.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
menu=root/"loader/source/menu.c"
main=root/"loader/source/main.c"
pad=root/"loader/source/FPad.c"
impl=root/"loader/include/maizo_v05_impl.h"

def once(source,old,new,why):
    n=source.count(old)
    if n!=1: raise RuntimeError(f"{why}: expected 1 match, got {n}: {old[:110]!r}")
    return source.replace(old,new,1)

def after_open(source,prototype,body,why):
    needle=prototype+"\n{"
    return once(source,needle,needle+"\n"+body,why)

# IMPORTANT: do not render a copy of the UI. Reuse all actual original v0.6
# MZ5_DrawLibrary / MZ5_Details / MZ5_QuickMenu / MZ_DrawSettings etc.
s=impl.read_text()
s=after_open(s,"static void MZ5_Init(void)",'''
    /* Simulated library state lives in RAM and never opens a FAT volume. */
    if(mz5_loaded)return;
    mz5_loaded=1;
    mz5_favorites_n=2;
    memcpy(mz5_favorites[0],"GZ2E01",7);
    memcpy(mz5_favorites[1],"GM4E01",7);
    mz5_recent_n=3;
    memcpy(mz5_recent[0],"GZ2E01",7);
    memcpy(mz5_recent[1],"GM4E01",7);
    memcpy(mz5_recent[2],"G4BE08",7);
    mz5_collection_n[0]=2;
    memcpy(mz5_collection[0][0],"GZ2E01",7);
    memcpy(mz5_collection[0][1],"GM4E01",7);
    mz5_collection_n[1]=1;
    memcpy(mz5_collection[1][0],"G4BE08",7);
    return;''',"seed in-memory data")
for proto in [
    "static void MZ5_Dir(void)",
    "static void MZ5_ListWrite(const char *file,char table[][7],int count)",
    "static void MZ5_MapperRead(void)",
    "static void MZ5_MapperWrite(void)",
    "static void MZ5_SaveDisplay(void)",
    "static void MZ5_WriteProfile(const gameinfo *g,const MZ5_Profile *cfg)",
]:
    s=after_open(s,proto,"    /* Preview: no persistent write and no device access. */\n    return;",proto)
s=after_open(s,"static bool MZ5_Copy(const char *from,const char *to)",
             "    /* Simulated backup/restore: never writes to disk. */\n    return true;","copy backend")
s=after_open(s,"static u32 MZ5_Filesize(const char *path)",
             "    /* Nonzero mock size makes save backup/restore screens navigable. */\n    return 256u*1024u;","save mock")
s=after_open(s,"static bool MZ5_MetadataDownload(void)",
             "    /* No network or downloads in the preview. */\n    return false;","metadata backend")
s=after_open(s,"static GRRLIB_texImg *MZ5_LoadBanner(const gameinfo *g)",
             "    /* No game files mounted: the same v0.6 detail-art fallback renders. */\n    return NULL;","banner backend")
s=after_open(s,"static void MZ5_GetTitle(const gameinfo *g,char *out,size_t max)",
             '    if(max)snprintf(out,max,"%s",g&&g->Name?g->Name:"GameCube");\n    return;',"title backend")
s=after_open(s,"static void MZ5_ReadProfile(const gameinfo *g,MZ5_Profile *cfg)",
             "    /* The actual preference UI reads an in-memory default. */\n    memset(cfg,0,sizeof(*cfg));\n    return;","game profile backend")
# Mock storage, leaving identical v0.6 rendering, layout and controls.
storage_stmt='''            if(state==FR_OK&&f_getfree(root,&free_clusters,&fs)==FR_OK && fs)
                free_mib=((u64)free_clusters*(u64)fs->csize*512u)/(1024u*1024u);'''
s=once(s,storage_stmt,storage_stmt+'''
            /* Offline mock: show mounted SD/USB without modifying the drive. */
            state=FR_OK;
            free_mib=d?16384:4096;''',"storage preview values")
# No FAT calls at all in preview storage or USB HID diagnostic pages.
# The UI is unchanged; status text and storage space are simulated instead.
s=once(s,"state=f_opendir_char(&dir,path);",
       "state=FR_NO_FILESYSTEM; /* preview: skip mounted volumes */",
       "disable opendir")
s=once(s,"if(f_open_char(&f,cfg_path,FA_READ|FA_OPEN_EXISTING)==FR_OK){",
       "if(0 && f_open_char(&f,cfg_path,FA_READ|FA_OPEN_EXISTING)==FR_OK){",
       "disable HID config FAT read")
impl.write_text(s)

s=menu.read_text()
s=after_open(s,"static void MZ_LoadPref(void)",
             "    /* Same v0.6 preferences page; no FAT reads in preview. */\n    mz_pref_loaded=1;\n    return;","UI preferences read")
s=after_open(s,"static void MZ_SavePref(void)",
             "    /* Preview settings exist only in RAM, never on USB/SD. */\n    return;","UI preferences write")
s=after_open(s,"static GRRLIB_texImg *MZ_LoadCover(const gameinfo *gi)",
             "    /* Use the same main-branch cover placeholder; no real FAT access. */\n    return NULL;","mock covers")
# Disable updates/downloads from the actual menus while retaining their views.
s=once(s,'if (net_init() < 0) {','if (1 || net_init() < 0) {',
       "disable cover network")
# Updated settings screen already calls MZ_DrawSettings() from the main UI.
idx=s.index("static bool UpdateSettingsMenu(MenuCtx *ctx)")
a=s[:idx];b=s[idx:]
b=once(b,"if(FPAD_X(0))","if(0 && FPAD_X(0))","disable updater")
b=b.replace("ReconfigVideo(rmode);","/* Dolphin preview: no hardware video mode switch. */")
s=a+b
# Main v0.6.1 UpdateGameSelectMenu provides native actionable sidebar
# navigation. The preview does not read real ISO data for Game Info.
s=once(s,"ctx->games.canShowInfo=(IsWiiU()&&!isWiiVC)||pos!=0;",
       "ctx->games.canShowInfo=false; /* preview: no disc metadata access */",
       "disable ISO info on preview")
# Entry point is in menu.c so its code calls the exact SAME static renderers.
s+=r'''

/* This frontend references the exact v0.6 renderer compiled into menu.c.
 * Not one line of its UI is recreated for the preview. */
void MaizoDolphinPreview(void)
{
    static NIN_CFG preview_config;
    static gameinfo demo[16];
    static const char *names[16]={
        "The Legend of Zelda: Twilight Princess",
        "Super Mario Sunshine",
        "Resident Evil 4",
        "Metroid Prime",
        "Mario Kart: Double Dash",
        "Luigi's Mansion",
        "Burnout 2: Point of Impact",
        "Sonic Adventure 2 Battle",
        "The Simpsons: Hit & Run",
        "Need for Speed Underground 2",
        "The Legend of Zelda: The Wind Waker",
        "Resident Evil Remake",
        "Super Smash Bros. Melee",
        "F-Zero GX",
        "Paper Mario: The Thousand-Year Door",
        "Super Mario Strikers"
    };
    static const char *ids[16]={
        "GZ2E01","GMSE01","G4BE08","GM8E01",
        "GM4E01","GLME01","GB2E51","GSNE8P",
        "GHQE7D","GUNE69","GZLE01","GBIE08",
        "GALE01","GFZE01","G8ME01","G4QE01"
    };
    MenuCtx ctx;
    int i;
    memset(&preview_config,0,sizeof(preview_config));
    preview_config.Magicbytes=0x01070CF6;
    preview_config.Version=NIN_CFG_VERSION;
    preview_config.Language=NIN_LAN_AUTO;
    preview_config.MaxPads=NIN_CFG_MAXPAD;
    preview_config.MemCardBlocks=2;
    preview_config.Config=NIN_CFG_USB|NIN_CFG_MEMCARDEMU;
    /* Swap out the physical-memory NIN_CFG pointer before any UI accesses. */
    ncfg=&preview_config;
    UseSD=false;
    mz_pref_loaded=1;
    mz_ui_language=0;
    mz_cover_enabled=1;
    mz5_loaded=0;
    MZ5_Init();
    for(i=0;i<16;i++){
        memset(&demo[i],0,sizeof(gameinfo));
        memcpy(demo[i].ID,ids[i],6);
        demo[i].Name=(char*)names[i];
        demo[i].Path=(char*)"usb:/games/demo/game.iso";
    }
    memset(&ctx,0,sizeof(ctx));
    ctx.games.gi=demo;
    ctx.games.gamecount=16;
    ctx.games.listMax=8;
    ctx.games.canBeBooted=true;
    ctx.games.canShowInfo=true;
    ctx.menuMode=0;
    ctx.redraw=true;
    /* Actual original first-run wizard, not an invented preview page. */
    MZ_Welcome();
    if(mz_open_settings){
        MZ_OptionsUi(demo,16);
        mz_open_settings=0;
    }
    MZ_ReleaseTextures();
    for(;;){
        int pos=ctx.games.posX+ctx.games.scrollX;
        int next=-1;
        VIDEO_WaitVSync();
        FPAD_Update();
        /* Preserve main library/settings flow. START selects storage. */
        if(FPAD_Start(0)){
            MZ5_Storage();
            ctx.redraw=true;
        } else if(FPAD_Cancel(0)){
            ctx.menuMode=!ctx.menuMode;
            ctx.settings.settingPart=0;
            ctx.settings.posX=0;
            memset(&ctx.held,0,sizeof(ctx.held));
            ctx.redraw=true;
        } else if(FPAD_Y(0)){
            if(ctx.menuMode==0){
                MZ5_QuickMenu(demo,16,pos);
                next=MZ5_Navigate(demo,16,pos,0);
                if(next>=0)ctx.games.scrollX=next;
            }else MZ_OptionsUi(demo,16);
            ctx.redraw=true;
        } else if(ctx.menuMode==0&&FPAD_X(0)){
            MZ5_Confirm("INFORMACOES DO JOGO",
                "Dolphin Preview v0.6 - dados de jogos simulados.");
            ctx.redraw=true;
        }
        if(ctx.menuMode==0){
            /* Use main v0.6.1 EXACT gameplay-menu navigation including all
             * eight functional sidebar options, not a second input handler. */
            if(UpdateGameSelectMenu(&ctx)){
                MZ5_Confirm("DOLPHIN PREVIEW",
                    "A interface e real; inicializar jogos esta desativado.");
                ctx.selected=false;
                ctx.redraw=true;
            }
        }else{
            if(FPAD_X(0)){
                MZ5_Confirm("DOLPHIN PREVIEW",
                    "Atualizacoes e instalacoes estao desativadas.");
                ctx.redraw=true;
            }else{
                /* Original Nintendont settings handler + main's MZ_DrawSettings. */
                UpdateSettingsMenu(&ctx);
            }
            if(ctx.redraw)MZ_DrawSettings(&ctx);
        }
        if(mz5_refresh){
            /* Do not attempt the physical Wii game scan. */
            mz5_refresh=false;
            ctx.redraw=true;
        }
        if(ctx.redraw){
            GRRLIB_Render();
            ClearScreen();
            ctx.redraw=false;
        }
    }
}
'''
menu.write_text(s)
# Keep FPAD simulator remapping readable without unexpectedly trapping inputs.
s=pad.read_text()
s=once(s,"u32 v=mz_keys[action]?mz_keys[action]:original;",
        "u32 v=original; /* Preview: remaps are displayed, not enforced. */",
        "navigation remap")
pad.write_text(s)

s=main.read_text()
s=once(s,'#include "font.h"','#include "font.h"\n#include "font_zip.h"',
       "font data header")
s=once(s,"int main(int argc, char **argv)\n{",r'''void MaizoDolphinPreview(void);
int main(int argc, char **argv)
{
    /* Dolphin-only entry, before RAMInit, IOS58, AHBPROT, NAND and all
     * low-level Wii hardware patching. No Nintendont game boot path runs. */
    void *preview_font=NULL;
    unsigned int preview_font_size=0;
    GRRLIB_Init();
    unzip_data(font_zip,font_zip_size,&preview_font,&preview_font_size);
    if(preview_font && preview_font_size)
        myFont=GRRLIB_LoadTTF(preview_font,preview_font_size);
    FPAD_Init();
    FPAD_Update();
    MaizoDolphinPreview();
    return 0;
''',"early preview main entry")
main.write_text(s)
print("OK: identical v0.6 UI renderers, mock backend, safe early Dolphin entry.")
