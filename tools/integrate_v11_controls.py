#!/usr/bin/env python3
"""Enable real shoulder inputs and Media FAT browser on the game selection UI."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
h=root/"include/FPad.h"
f=root/"source/FPad.c"
m=root/"source/menu.c"
text=h.read_text()
anchor="bool FPAD_Y( bool ILock );"
assert text.count(anchor)==1
h.write_text(text.replace(anchor,anchor+
    "\nbool FPAD_MaizoL(void);\nbool FPAD_MaizoR(void);",1))
text=f.read_text()
assert "FPAD_MaizoL(void)" not in text
text+=r"""
bool FPAD_MaizoL(void)
{
    static bool previous=false;
    bool held=(PAD_Pressed & PAD_TRIGGER_L) ||
              (WPAD_Pressed & WPAD_CLASSIC_BUTTON_FULL_L) ||
              (WiiDRC_Pressed & WIIDRC_BUTTON_L);
    bool event=held&&!previous;
    previous=held;return event;
}
bool FPAD_MaizoR(void)
{
    static bool previous=false;
    bool held=(PAD_Pressed & PAD_TRIGGER_R) ||
              (WPAD_Pressed & WPAD_CLASSIC_BUTTON_FULL_R) ||
              (WiiDRC_Pressed & WIIDRC_BUTTON_R);
    bool event=held&&!previous;
    previous=held;return event;
}
"""
f.write_text(text)
text=m.read_text()
anchor="static bool UpdateGameSelectMenu(MenuCtx *ctx)\n{"
assert text.count(anchor)==1
text=text.replace(anchor,anchor+r"""
    bool left=FPAD_MaizoL(),right=FPAD_MaizoR();
    if(left||right){
        /* Fix R/L blank panel: this function returns before the normal
           MZ5_DrawLibrary(ctx) call. Draw the active screen now, before
           SelectGame() commits the GX buffer. */
        mz11_dashboard^=1;
        if(mz11_dashboard){
            mz11_media_loaded=0;
            mz11_media_depth=0;
            mz11_media_page=0;
            mz11_media_path[0]=0;
            MZ11_DrawMedia();
        }else{
            MZ5_DrawLibrary(ctx);
        }
        ctx->redraw=true;
        return false;
    }
    if(mz11_dashboard){
        bool changed=false;
        if(FPAD_Down_Repeat(ctx)){MZ11_MediaMove(1);changed=true;}
        else if(FPAD_Up_Repeat(ctx)){MZ11_MediaMove(-1);changed=true;}
        else if(FPAD_Right_Repeat(ctx)){MZ11_MediaCategory(1);changed=true;}
        else if(FPAD_Left_Repeat(ctx)){MZ11_MediaCategory(-1);changed=true;}
        else if(FPAD_OK(0)){MZ11_MediaOpen();changed=true;}
        else if(FPAD_Cancel(0)){
            if(mz11_media_depth)MZ11_MediaBack();
            else mz11_dashboard=0;
            changed=true;
        }
        if(changed||ctx->redraw){
            /* Media list and returning library must repaint explicitly.
               They otherwise disappear when the old framebuffer clears. */
            if(mz11_dashboard)MZ11_DrawMedia();
            else MZ5_DrawLibrary(ctx);
            ctx->redraw=true;
        }
        return false;
    }
""",1)
old=("if(mz7_view==0)next=MZ5_Navigate(ctx->games.gi,count,pos,1);\n"
     "        else next=MZ5_Navigate(ctx->games.gi,count,pos,mz7_columns);")
assert text.count(old)==1
text=text.replace(old,"if(mz7_view==0)next=pos;\n"
   "        else next=MZ5_Navigate(ctx->games.gi,count,pos,1);",1)
old=("if(mz7_view==0){\n"
     "            mz6_nav_area=1;ctx->redraw=true;\n"
     "        }else next=MZ5_Navigate(ctx->games.gi,count,pos,-mz7_columns);")
assert text.count(old)==1
text=text.replace(old,"if(mz7_view==0)next=pos;\n"
   "        else next=MZ5_Navigate(ctx->games.gi,count,pos,-1);",1)
m.write_text(text)
print("v11 shoulder dashboard inputs and OPL list navigation applied")
