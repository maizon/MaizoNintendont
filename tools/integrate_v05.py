#!/usr/bin/env python3
"""Apply MaizoNintendont v0.5 without changing the Nintendont kernel.
Run on top of the original master+Maizo v0.2.1 patch in CI.
All patches fail if upstream anchors change, rather than silently corrupting code.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
menu=root/"loader/source/menu.c"
pad=root/"loader/source/FPad.c"
hid=root/"loader/source/HID.c"
main=root/"loader/source/main.c"

def one(s,old,new):
    n=s.count(old)
    if n!=1:
        raise RuntimeError(f"Anchor count {n} expected 1: {old[:110]!r}")
    return s.replace(old,new,1)

def between(s,beg,end,replacement):
    a=s.index(beg)
    b=s.index(end,a+len(beg))
    return s[:a]+replacement+s[b:]

s=menu.read_text()
assert '#include "maizo_fallback_png.h"' in s
assert 'static void MZ_OptionsUi(' in s
assert 'static bool UpdateGameSelectMenu(MenuCtx *ctx)' in s
s=one(s,'/** Key repeat wrapper functions. **/',
      '#include "maizo_v05_impl.h"\n\n/** Key repeat wrapper functions. **/')
start='static bool UpdateGameSelectMenu(MenuCtx *ctx)\n{'
end='/**\n * Get a description for the Settings menu.'
game_menu=r'''static bool UpdateGameSelectMenu(MenuCtx *ctx)
{
    int count=ctx->games.gamecount;
    int pos=ctx->games.posX+ctx->games.scrollX;
    int next=-1;
    MZ5_Init();
    ctx->games.canBeBooted=(count>0 && MZ5_Visible(ctx->games.gi,count,NULL)>0);
    if(!ctx->games.canBeBooted) {
        ctx->games.canShowInfo=false;
        if(ctx->redraw)MZ5_DrawLibrary(ctx);
        return false;
    }
    if(pos<0||pos>=count||!MZ5_Match(&ctx->games.gi[pos])) {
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
    if(FPAD_Right_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,1);
    else if(FPAD_Left_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,-1);
    else if(FPAD_Down_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,4);
    else if(FPAD_Up_Repeat(ctx))next=MZ5_Navigate(ctx->games.gi,count,pos,-4);
    if(next>=0 && next!=pos){
        ctx->games.posX=0;
        ctx->games.scrollX=next;
        ctx->redraw=true;
        ctx->saveSettings=true;
        if((ncfg->Config&NIN_CFG_CHEATS)&&(ncfg->Config&NIN_CFG_CHEAT_PATH))
            ncfg->Config &= ~(NIN_CFG_CHEATS|NIN_CFG_CHEAT_PATH);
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
s=between(s,start,end,game_menu)
# Y brings all-in-one launcher action menu from the library; settings still
# have their own interface customization screen.
start='''        if (FPAD_Y(0)) {
            if(ctx.menuMode == 0) MZ_CoverMenu(gi,gamecount);
            else MZ_OptionsUi(gi,gamecount);
            ctx.redraw = true;
        }'''
replacement='''        if (FPAD_Y(0)) {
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
        }
        if(mz5_refresh) {
            /* Live reload on device changes, with the original scanner. */
            u32 n;
            for(n=0;n<gamecount;n++) {
                if(gi[n].Flags&GIFLAG_NAME_ALLOC)free(gi[n].Name);
                free(gi[n].Path);
            }
            gamecount=0;
            devState=LoadGameList(gi,MAX_GAMES,&gamecount);
            memset(&ctx.held,0,sizeof(ctx.held));
            ctx.games.gamecount=gamecount;
            ctx.games.posX=0;
            ctx.games.scrollX=0;
            ctx.games.listMax=gamecount<15?gamecount:15;
            MZ5_ResetDeviceState();
            MZ5_Init();
            mz5_refresh=false;
            ctx.redraw=true;
        }'''
s=one(s,start,replacement)
s=one(s,
      'devState = LoadGameList(&gi[0], MAX_GAMES, &gamecount);\n'
      '\tif (devState != DEV_NO_OPEN) MZ_Welcome();',
      'devState = LoadGameList(&gi[0], MAX_GAMES, &gamecount);\n'
      '\tif (devState != DEV_NO_OPEN) MZ_Welcome();\n'
      '\tMZ5_Init();')
# Record a selection BEFORE the original list is freed. Global settings
# are saved by main.c before per-game overrides are applied to memory.
s=one(s,
      '\t// Free allocated memory in the game list.\n',
      '\tif(ctx.selected && ctx.games.canBeBooted) {\n'
      '\t\tu32 idx=ctx.games.posX+ctx.games.scrollX;\n'
      '\t\tif(idx<gamecount)MZ5_OnSelectedGame(&gi[idx]);\n'
      '\t}\n'
      '\t// Free allocated memory in the game list.\n')

# Expand the v0.2 interface settings page, not only the launcher quick menu:
# optional HID diagnostics, novice keymapper and CRT in Settings itself.
s=one(s,'static void MZ_OptionsUi(const gameinfo *games,int count)\n{',
    'static void MZ5_Diagnostics(void);\n'
    'static void MZ5_Keymapper(void);\n'
    'static void MZ5_ToggleCRT(void);\n'
    'static void MZ_OptionsUi(const gameinfo *games,int count)\n{')
s=one(s,'for(i=0;i<5;++i)', 'for(i=0;i<8;++i)')
s=one(s,'int y=140+i*51;', 'int y=105+i*42;')
s=one(s,'''            if(i==4) snprintf(title,sizeof(title),"%s",
                MZ_T("Voltar","Back","Volver"));''',
'''            if(i==4) snprintf(title,sizeof(title),"%s",
                MZ_T("Diagnostico USB / HID","USB / HID Diagnostics",
                     "Diagnostico USB / HID"));
            if(i==5) snprintf(title,sizeof(title),"%s",
                MZ_T("Mapear botoes (facil)","Map buttons (easy)",
                     "Configurar botones (facil)"));
            if(i==6) snprintf(title,sizeof(title),"%s",
                MZ_T("Alternar modo CRT","Toggle CRT display",
                     "Cambiar modo CRT"));
            if(i==7) snprintf(title,sizeof(title),"%s",
                MZ_T("Voltar","Back","Volver"));''')
s=one(s,'if(FPAD_Down(0)) focus=(focus+1)%5;',
          'if(FPAD_Down(0)) focus=(focus+1)%8;')
s=one(s,'if(FPAD_Up(0)) focus=(focus+4)%5;',
          'if(FPAD_Up(0)) focus=(focus+7)%8;')
s=one(s,'''            if(focus==3) MZ_CoverMenu(games,count);
            if(focus==4) break;''',
'''            if(focus==3) MZ_CoverMenu(games,count);
            if(focus==4) MZ5_Diagnostics();
            if(focus==5) MZ5_Keymapper();
            if(focus==6) MZ5_ToggleCRT();
            if(focus==7) break;''')

menu.write_text(s)
print("v0.5 menu UI integrated")

# Loader-side input mapper. Do not modify game-side PADReadGC or ARM kernel.
s=pad.read_text()
inject=r'''
/* Maizo keymapper: overrides PowerPC loader navigation only.
 * WPAD and DRC continue using the original input paths.
 * START remains fixed, and START+X+Y resets mapping in RAM. */
static u32 mz_keys[8];
void FPAD_MaizoSetMap(int action, u32 mask)
{
    if(action>=0 && action<8 && mask && !(mask&~0xFFFFu))
        mz_keys[action]=mask;
}
u32 FPAD_MaizoGetMap(int action)
{
    if(action<0||action>=8)return 0;
    return mz_keys[action];
}
u32 FPAD_MaizoRawButtons(void) {return PAD_Pressed;}
void FPAD_MaizoResetMaps(void) {memset(mz_keys,0,sizeof(mz_keys));}
static bool MaizoKey(int action,u32 original)
{
    u32 v=mz_keys[action]?mz_keys[action]:original;
    return (PAD_Pressed&v)!=0;
}
'''
s=one(s,'#define DELAY_START\t900',inject+'\n#define DELAY_START\t900')
changes=[
    ("(PAD_Pressed & PAD_BUTTON_UP)","MaizoKey(0,PAD_BUTTON_UP)"),
    ("(PAD_Pressed & PAD_BUTTON_DOWN)","MaizoKey(1,PAD_BUTTON_DOWN)"),
    ("(PAD_Pressed & PAD_BUTTON_LEFT)","MaizoKey(2,PAD_BUTTON_LEFT)"),
    ("(PAD_Pressed & PAD_BUTTON_RIGHT)","MaizoKey(3,PAD_BUTTON_RIGHT)"),
    ("( PAD_Pressed & PAD_BUTTON_A )","MaizoKey(4,PAD_BUTTON_A)"),
    ("( PAD_Pressed & PAD_BUTTON_B )","MaizoKey(5,PAD_BUTTON_B)"),
    ("( PAD_Pressed & PAD_BUTTON_X )","MaizoKey(6,PAD_BUTTON_X)"),
    ("( PAD_Pressed & PAD_BUTTON_Y )","MaizoKey(7,PAD_BUTTON_Y)")
]
for old,new in changes:s=one(s,old,new)
s=one(s,
      '\t//Power Button\n',
      '\t// Emergency reset: physical START + X + Y on GC/HID controller.\n'
      '\tif((PAD_Pressed & (PAD_BUTTON_START|PAD_BUTTON_X|PAD_BUTTON_Y)) ==\n'
      '\t   (PAD_BUTTON_START|PAD_BUTTON_X|PAD_BUTTON_Y))\n'
      '\t\tFPAD_MaizoResetMaps();\n'
      '\t//Power Button\n')
pad.write_text(s)
print("v0.5 loader input mapper integrated")

s=hid.read_text()
s=one(s,'#define HID_STATUS 0xD3003440',
      'volatile u32 MaizoHID_VID=0,MaizoHID_PID=0;\n'
      'volatile u32 MaizoHID_ConfigStatus=0,MaizoHID_ConfigBytes=0;\n\n'
      '#define HID_STATUS 0xD3003440')
s=one(s,
     '\tunsigned int DevicePID = *(vu32*)HID_CFG_SIZE;\n',
     '\tunsigned int DevicePID = *(vu32*)HID_CFG_SIZE;\n'
     '\tMaizoHID_VID=DeviceVID;MaizoHID_PID=DevicePID;\n'
     '\tMaizoHID_ConfigStatus=0;MaizoHID_ConfigBytes=0;\n')
s=one(s,
     '\t\tsize_t fsize = f.obj.objsize;\n\t\tUINT read;\n'
     '\t\tf_read(&f, (void*)HID_CFG_FILE, fsize, &read);\n'
     '\t\tDCFlushRange((void*)HID_CFG_FILE, fsize);\n'
     '\t\tf_close(&f);\n'
     '\t\t*(vu32*)HID_CFG_SIZE = fsize;',
     '\t\tsize_t fsize = f.obj.objsize;\n'
     '\t\tUINT read=0;\n'
     '\t\t/* Do not overwrite protected loader memory at 0x93004000. */\n'
     '\t\tif(fsize>0x900){\n'
     '\t\t\tf_close(&f);\n'
     '\t\t\tMaizoHID_ConfigStatus=3;\n'
     '\t\t\t*(vu32*)HID_CFG_SIZE=0;\n'
     '\t\t} else {\n'
     '\t\t\tFRESULT result=f_read(&f,(void*)HID_CFG_FILE,fsize,&read);\n'
     '\t\t\tf_close(&f);\n'
     '\t\t\tif(result==FR_OK && read==fsize){\n'
     '\t\t\t\tDCFlushRange((void*)HID_CFG_FILE,fsize);\n'
     '\t\t\t\tMaizoHID_ConfigBytes=fsize;\n'
     '\t\t\t\tMaizoHID_ConfigStatus=1;\n'
     '\t\t\t\t*(vu32*)HID_CFG_SIZE=fsize;\n'
     '\t\t\t} else {\n'
     '\t\t\t\tMaizoHID_ConfigStatus=2;\n'
     '\t\t\t\t*(vu32*)HID_CFG_SIZE=0;\n'
     '\t\t\t}\n'
     '\t\t}')
s=one(s,
     '\t\t// No controller configuration file.\n'
     '\t\t*(vu32*)HID_CFG_SIZE = 0;',
     '\t\t// No controller configuration file.\n'
     '\t\tMaizoHID_ConfigStatus=2;\n'
     '\t\t*(vu32*)HID_CFG_SIZE = 0;')
hid.write_text(s)
print("v0.5 non-invasive HID diagnostics integrated")

s=main.read_text()
s=one(s,'#include "menu.h"','#include "menu.h"\nextern void MZ5_ApplyGamePreferences(void);')
# Insert after the original config-save block (not inside), so per-game
# options never contaminate the user's global nincfg.bin.
needle='\tif(SaveSettings)\n\t{'
start=s.index(needle)
open_brace=s.index('{',start)
depth=0;end=-1
for i in range(open_brace,len(s)):
    if s[i]=='{':depth+=1
    elif s[i]=='}':
        depth-=1
        if depth==0:end=i+1;break
if end<0:raise RuntimeError("Could not locate end of config-save block")
s=s[:end] + '\n\t/* Apply supported per-game choices only after saving global settings. */\n\tMZ5_ApplyGamePreferences();\n' + s[end:]
main.write_text(s)
print("v0.5 transient per-game preference application integrated")
