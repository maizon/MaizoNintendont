/* Maizo module loader for standalone Wii DOL homebrews.
 * Independent GPL-compatible implementation. Does not patch the GC kernel.
 * WiiMC remains its own process, codecs and resources; it is not linked in.
 *
 * Uses a tiny position-independent PPC trampoline so a newly loaded DOL
 * may safely overwrite the Maizo loader's own MEM1 text/data sections.
 * Never attempt this from inside a running GameCube title.
 */
#include <gccore.h>
#include <ogcsys.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "ff_utf8.h"
#include "global.h"

#define MZ11_STAGE_BASE   0x93400000u
#define MZ11_STAGE_BYTES  (12u*1024u*1024u)
#define MZ11_STUB_BASE    0x93300000u
#define MZ11_ARG_BASE     0x93310000u
#define MZ11_TABLE_BASE   0x93320000u
#define MZ11_GUARD_BASE   0x93300000u

typedef struct {u32 dest,src,len,flags;} MZ11_Copy;
typedef struct {
    u32 entry;
    u32 args;
    u32 args_bytes;
    u32 reserved;
    MZ11_Copy copies[19];
} MZ11_CopyTable;

extern const unsigned char MZ11_PpcTrampolineStart[];
extern const unsigned char MZ11_PpcTrampolineEnd[];
extern void __exception_closeall(void);
extern s32 __IOS_LaunchNewIOS(s32 ios);
extern void CloseDevices(void);
extern void GRRLIB_Exit(void);

static u32 MZ11_ReadBE32(const unsigned char *p)
{
    return ((u32)p[0]<<24)|((u32)p[1]<<16)|((u32)p[2]<<8)|p[3];
}
static int MZ11_RangeValid(u32 addr,u32 bytes)
{
    u32 upper;
    if(!bytes||addr+bytes<addr)return 0;
    if(addr>=0x80004000u && addr<0x81800000u)upper=0x81800000u;
    else if(addr>=0x90000000u && addr<MZ11_GUARD_BASE)
        upper=MZ11_GUARD_BASE;
    else return 0; /* Never clobber stage, trampoline, table, or stack. */
    return bytes<=upper-addr;
}
static int MZ11_PrepareDol(const u8 *raw,u32 size,MZ11_CopyTable *tab)
{
    int i,idx=0,entry_ok=0;
    u32 entry;
    if(size<0xe4 || size>MZ11_STAGE_BYTES)return 0;
    entry=MZ11_ReadBE32(raw+0xe0);
    memset(tab,0,sizeof(*tab));
    for(i=0;i<18;i++){
        int n=(i<7)?i:i-7;
        u32 off=MZ11_ReadBE32(raw+(i<7?0:0x1c)+n*4);
        u32 addr=MZ11_ReadBE32(raw+(i<7?0x48:0x64)+n*4);
        u32 len=MZ11_ReadBE32(raw+(i<7?0x90:0xac)+n*4);
        if(!len)continue;
        if(off<0xe4||off>size||len>size-off ||
           !MZ11_RangeValid(addr,len))return 0;
        tab->copies[idx].dest=addr;
        tab->copies[idx].src=MZ11_STAGE_BASE+off;
        tab->copies[idx].len=len;
        tab->copies[idx].flags=(i<7)?1:0;
        idx++;
        if(i<7 && entry>=addr &&
           (u32)(entry-addr)<len &&
           (u32)(entry-addr)+8+sizeof(struct __argv)<=len)
            entry_ok=1;
    }
    /* Initial crt0 header must reserve the argv area at entry+8. */
    if(!entry_ok || idx<1)return 0;
    if(!MZ11_RangeValid(MZ11_ReadBE32(raw+0xd8),
                        MZ11_ReadBE32(raw+0xdc)) &&
       MZ11_ReadBE32(raw+0xdc))return 0;
    tab->entry=entry;
    tab->args=MZ11_ARG_BASE;
    tab->args_bytes=sizeof(struct __argv);
    return 1;
}
/* Returning indicates error; successful chainload never returns. */
int MZ11_BootDol(const char *path,const char *media)
{
    FIL f;
    FRESULT status;
    UINT got=0;
    u8 *staged=(u8*)MZ11_STAGE_BASE;
    MZ11_CopyTable *tab=(MZ11_CopyTable*)MZ11_TABLE_BASE;
    struct __argv *args=(struct __argv*)MZ11_ARG_BASE;
    char *command=(char*)(MZ11_ARG_BASE+0x100);
    size_t first,second=0;
    u32 size,stub_bytes;
    void (*tramp)(void*);
    if(!path || strlen(path)>170)return -1;
    first=strlen(path)+1;
    if(media){
        second=strlen(media)+1;
        if(second>360)return -2;
    }
    if(first+second>512)return -2;
    status=f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING);
    if(status!=FR_OK)return -3;
    size=(u32)f_size(&f);
    if(size<0xe4 || size>MZ11_STAGE_BYTES){
        f_close(&f);return -4;
    }
    /* In the loader (before GC boot) MEM2 at 0x93400000 is scratch.
       Stage input BEFORE changing any loaded code, without malloc. */
    status=f_read(&f,staged,size,&got);
    f_close(&f);
    if(status!=FR_OK || got!=size)return -5;
    if(!MZ11_PrepareDol(staged,size,tab))return -6;
    stub_bytes=(u32)(MZ11_PpcTrampolineEnd-MZ11_PpcTrampolineStart);
    if(stub_bytes<32 || stub_bytes>4096)return -7;
    memset(args,0,sizeof(*args));
    memset(command,0,first+second);
    memcpy(command,path,first);
    if(second)memcpy(command+first,media,second);
    args->argvMagic=ARGV_MAGIC;
    args->commandLine=command;
    args->length=first+second;
    args->argc=media?2:1;
    args->argv=&args->commandLine;
    args->endARGV=args->argv+1;
    memcpy((void*)MZ11_STUB_BASE,MZ11_PpcTrampolineStart,stub_bytes);
    DCFlushRange((void*)MZ11_STUB_BASE,stub_bytes);
    ICInvalidateRange((void*)MZ11_STUB_BASE,stub_bytes);
    DCFlushRange(staged,size);
    DCFlushRange(tab,sizeof(*tab));
    DCFlushRange(args,sizeof(*args));
    DCFlushRange(command,first+second);
    /* Nintendont's mounted FAT state MUST be closed before IOS58 reboot.
       This is a one-way chainload: control is transferred to the module. */
    GRRLIB_Exit();
    CloseDevices();
    __IOS_LaunchNewIOS(58);
    SYS_ResetSystem(SYS_SHUTDOWN,0,0);
    __exception_closeall();
    tramp=(void(*)(void*))MZ11_STUB_BASE;
    tramp(tab);
    return -8;
}
