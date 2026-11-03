#!/usr/bin/env python3
"""Opt-in Maizo return-to-forwarder preparation (Nintendont loader only).

This does NOT launch a DOL from the GameCube runtime. A full STUBHAXX caller
can redirect to an *already installed* Wii channel (e.g. a Maizo forwarder);
that channel must itself load sd:/apps/Maizo/boot.dol or USB equivalent.
No channel is installed, no kernel/HID code is changed, and fallback remains
the original HBC/full-loader stub.
"""
from pathlib import Path
import sys

if len(sys.argv)!=2:
    raise SystemExit("usage: integrate_v07_return.py <nintendont-source>")
path=Path(sys.argv[1])/"loader/source/main.c"
s=path.read_text()
anchor="static u8 loader_stub[0x1C00]; //save internally to prevent overwriting"
assert s.count(anchor)==1, "unexpected loader stub anchor"

insert=r'''
/*
 * Maizo return routing: only retarget an already valid HBC STUBHAXX.
 *
 * A GameCube application cannot simply call a filesystem DOL. The exit
 * stub executes after the game/kernel shutdown and launches an INSTALLED
 * Wii title. An optional Maizo forwarder can then load boot.dol from SD/USB.
 * Without a forwarder, the existing HBC / caller stub is left byte-exact.
 *
 * Configuration (user-supplied, NOT auto-installed):
 * sd:/apps/MaizoNintendont/return_title.cfg  OR
 * usb:/apps/MaizoNintendont/return_title.cfg
 * 16 ASCII hexadecimal characters for an installed 00010001XXXXXXXX title.
 * An invalid or unavailable title is ignored. No NAND writes.
 */
#define MZ_RETURN_STUB_SIZE 0x1800
#define MZ_RETURN_TITLE_OFFSET 0xE62
/* A DOL header has 7 text and 11 data segments, all big-endian. */
static u32 MZ_DolWord(const u8 *buf,unsigned int pos)
{
    return ((u32)buf[pos]<<24)|((u32)buf[pos+1]<<16)|
           ((u32)buf[pos+2]<<8)|buf[pos+3];
}
/*
 * Header-only check: do not execute/read a DOL from here. A forwarder will
 * load it later. Reject truncated/out-of-memory-range sections and entries
 * outside executable text to avoid redirecting to junk placeholders.
 */
static int MZ_DolHeaderValid(const u8 *h,u32 bytes)
{
    u32 entry=MZ_DolWord(h,0xE0);
    int hasEntry=0,i;
    if(bytes<4096 || bytes>32*1024*1024)return 0;
    for(i=0;i<18;i++){
        const unsigned int slot=(unsigned int)(i<7?i:i-7);
        u32 off=MZ_DolWord(h,(i<7?0:0x1C)+slot*4);
        u32 addr=MZ_DolWord(h,(i<7?0x48:0x64)+slot*4);
        u32 sz=MZ_DolWord(h,(i<7?0x90:0xAC)+slot*4);
        u32 limit;
        if(!sz)continue;
        if(off<0xE4 || off>bytes || sz>bytes-off)return 0;
        if(addr>=0x80000000u && addr<0x81800000u)
            limit=0x81800000u;
        else if(addr>=0x90000000u && addr<0x94000000u)
            limit=0x94000000u;
        else return 0;
        if(sz>limit-addr)return 0;
        if(i<7 && entry>=addr && entry-addr<sz)
            hasEntry=1;
    }
    return hasEntry;
}
static int MZ_RootHasDol(const char *root)
{
    char path[96];
    FIL f;
    FRESULT result;
    u8 hdr[0xE4];
    UINT got=0;
    u32 bytes;
    snprintf(path,sizeof(path),"%s:/apps/Maizo/boot.dol",root);
    result=f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING);
    if(result!=FR_OK)return 0;
    if(f_size(&f)>32u*1024u*1024u){
        f_close(&f);
        return 0;
    }
    bytes=(u32)f_size(&f);
    result=f_read(&f,hdr,sizeof(hdr),&got);
    f_close(&f);
    return result==FR_OK && got==sizeof(hdr) &&
           MZ_DolHeaderValid(hdr,bytes);
}
static int MZ_ParseReturnTitle(const char *root,u64 *value)
{
    FIL f;
    char path[112],b[18]={0};
    UINT read=0;
    u64 id=0;
    unsigned int n;
    int i;
    snprintf(path,sizeof(path),
        "%s:/apps/MaizoNintendont/return_title.cfg",root);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return 0;
    n=(unsigned int)f_size(&f);
    if(n<16 || n>18 ||
       f_read(&f,b,n,&read)!=FR_OK || read!=n){
        f_close(&f);
        return 0;
    }
    f_close(&f);
    for(i=0;i<16;i++){
        unsigned char c=(unsigned char)b[i];
        unsigned int d;
        if(c>='0'&&c<='9')d=c-'0';
        else if(c>='A'&&c<='F')d=c-'A'+10;
        else if(c>='a'&&c<='f')d=c-'a'+10;
        else return 0;
        id=(id<<4)|d;
    }
    if((n==17 && b[16]!='\n') ||
       (n==18 && (b[16]!='\r'||b[17]!='\n')))
        return 0;
    if((id>>32)!=0x00010001ULL)return 0;
    *value=id;
    return 1;
}
static void MZ_PrepareReturnStub(void)
{
    const char *first=GetRootDevice();
    const char *second=(!strcmp(first,"sd"))?"usb":"sd";
    const char *roots[2]={first,second};
    int i;
    u64 title;
    u32 views=0;
    u8 *stub=loader_stub;
    /* Nintendont's resetstub only jumps to STUBHAXX when BOTH tags match. */
    if(memcmp(stub+4,"STUBHAXX",8)!=0){
        gprintf("Maizo return: original caller has no STUBHAXX; unchanged\n");
        return;
    }
    for(i=0;i<2;i++){
        const char *root=roots[i];
        if(!MZ_RootHasDol(root))continue;
        if(!MZ_ParseReturnTitle(root,&title))continue;
        /* Require the configured title to be installed and readable.
         * ES_GetNumTicketViews is read-only; no NAND modification.
         */
        views=0;
        if(ES_GetNumTicketViews(title,&views)<0 || !views)continue;
        /*
         * HBC stub title encoding, matching USB Loader GX lstub.cpp:
         * title bytes at offset 0xE62 in the existing HBC stub.
         * Do NOT overwrite the stub code or replace it with a tiny stub.
         */
        stub[MZ_RETURN_TITLE_OFFSET+0]=(u8)(title>>56);
        stub[MZ_RETURN_TITLE_OFFSET+1]=(u8)(title>>48);
        stub[MZ_RETURN_TITLE_OFFSET+8]=(u8)(title>>40);
        stub[MZ_RETURN_TITLE_OFFSET+9]=(u8)(title>>32);
        stub[MZ_RETURN_TITLE_OFFSET+4]=(u8)(title>>24);
        stub[MZ_RETURN_TITLE_OFFSET+5]=(u8)(title>>16);
        stub[MZ_RETURN_TITLE_OFFSET+12]=(u8)(title>>8);
        stub[MZ_RETURN_TITLE_OFFSET+13]=(u8)title;
        gprintf("Maizo return: installed forwarder selected from %s\n",root);
        return;
    }
    gprintf("Maizo return: no eligible installed forwarder; caller stub kept\n");
}
'''
s=s.replace(anchor,anchor+"\n"+insert,1)
# The previous implementation called MZ_PrepareReturnStub after FAT teardown.
# Move it BEFORE CloseDevices so the boot.dol and title config can be read.
unmount='\t//sync changes\n\tCloseDevices();'
copy='memcpy((void*)0x93010010, loader_stub, 0x1800);'
assert s.count(unmount)==1 and s.count(copy)==1
assert s.index(unmount)<s.index(copy), "Nintendont startup order changed"
s=s.replace(unmount,'\tMZ_PrepareReturnStub();\n'+unmount,1)
assert s.index('MZ_PrepareReturnStub();')<s.index('\tCloseDevices();')
path.write_text(s)
print("Maizo return: call executes while FAT is mounted")
