#!/usr/bin/env python3
"""Persist and restore Maizo Home selection/view/filter between Wii reboots.

Applied after integrate_v07.py, before Nintendont compilation. Does not
modify the ARM kernel, PAD mapping or game boot sequence.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1])/"loader"
impl=root/"include/maizo_v05_impl.h"
menu=root/"source/menu.c"
s=impl.read_text()
anchor="static GRRLIB_texImg *mz7_icons[4];"
assert s.count(anchor)==1, "v0.7 session helper anchor missing"
helper=r'''
/* Session snapshot is kept on the active storage device, not in nincfg.bin.
 * Save before freeing the game list; restore only for a known ID currently
 * present on the same root. Short fixed-size format prevents corrupt state.
 */
#define MZ7_SESSION_SIZE 40
static unsigned char MZ7_SessionChecksum(const unsigned char *p)
{
    unsigned char sum=0x57;
    int i;
    for(i=0;i<MZ7_SESSION_SIZE-1;i++)sum=(unsigned char)(sum^p[i]);
    return sum;
}
static void MZ7_SaveSession(const gameinfo *g)
{
    unsigned char b[MZ7_SESSION_SIZE]={0};
    char path[160],id[7];
    FIL f;UINT written=0;
    int view,filter;
    if(!MZ_Id(g,id))return;
    MZ7_Load();
    b[0]='M';b[1]='Z';b[2]='S';b[3]='1';
    view=(mz7_view==1)?1:0;
    filter=(mz5_filter>=0&&mz5_filter<=5)?mz5_filter:0;
    b[4]=1;
    b[5]=(unsigned char)view;
    b[6]=(unsigned char)filter;
    memcpy(&b[7],id,6);
    memcpy(&b[13],mz5_query,25);
    b[38]=(unsigned char)(UseSD?0:1);
    b[39]=MZ7_SessionChecksum(b);
    MZ5_Dir();
    MZ5_Path(path,sizeof(path),"session07.bin");
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        if(f_write(&f,b,sizeof(b),&written)!=FR_OK ||
           written!=sizeof(b))
            gprintf("Maizo: session write was incomplete\n");
        f_close(&f);
    }
}
static int MZ7_RestoreSession(const gameinfo *games,int count)
{
    unsigned char b[MZ7_SESSION_SIZE]={0};
    char path[160];
    FIL f;UINT read=0;
    int i,j;
    MZ7_Load();
    MZ5_Path(path,sizeof(path),"session07.bin");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return -1;
    if(f_size(&f)!=sizeof(b) ||
       f_read(&f,b,sizeof(b),&read)!=FR_OK || read!=sizeof(b)){
        f_close(&f);
        return -1;
    }
    f_close(&f);
    if(memcmp(b,"MZS1",4)!=0 || b[4]!=1 ||
       b[5]>1 || b[6]>5 || b[38]!=(unsigned char)(UseSD?0:1) ||
       b[39]!=MZ7_SessionChecksum(b))return -1;
    for(i=0;i<6;i++)
        if(!isalnum((unsigned char)b[7+i]))return -1;
    for(i=0;i<25;i++)if(b[13+i]==0)break;
    /* Reject unterminated or corrupt search queries. */
    if(i==25)return -1;
    for(j=0;j<count;j++){
        char id[7];
        if(MZ_Id(&games[j],id)&&memcmp(id,b+7,6)==0){
            mz7_view=b[5];
            mz5_filter=b[6];
            memcpy(mz5_query,&b[13],25);
            mz5_query[24]=0;
            return j;
        }
    }
    return -1;
}
'''
s=s.replace(anchor,helper+"\n"+anchor,1)
impl.write_text(s)
s=menu.read_text()
start=s.index("static int SelectGame(void)\n{")
end=s.index("/**\n * Select the source device and game.",start)
block=s[start:end]
anchor="if(idx<gamecount)MZ5_OnSelectedGame(&gi[idx]);"
assert block.count(anchor)==1, "save-before-free anchor changed"
block=block.replace(anchor,
    "if(idx<gamecount){\n"
    "            MZ7_SaveSession(&gi[idx]);\n"
    "            MZ5_OnSelectedGame(&gi[idx]);\n"
    "        }",1)
anchor="\twhile(1)\n\t{\n\t\tVIDEO_WaitVSync();"
assert block.count(anchor)==1,"SelectGame loop anchor changed"
block=block.replace(anchor,
    "\t/* Restore session only after the current game list has loaded. */\n"
    "\t{\n"
    "\t\tint last=MZ7_RestoreSession(gi,gamecount);\n"
    "\t\tif(last>=0){\n"
    "\t\t\tctx.games.posX=0;\n"
    "\t\t\tctx.games.scrollX=last;\n"
    "\t\t\tctx.redraw=true;\n"
    "\t\t}\n"
    "\t}\n\n"+anchor,1)
s=s[:start]+block+s[end:]
menu.write_text(s)
print("Maizo session: per-device last game, Home/Library, filters and query integrated")
