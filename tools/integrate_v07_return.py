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
static int MZ_RootHasDol(const char *root)
{
    char path[96];
    FIL f;
    FRESULT result;
    snprintf(path,sizeof(path),"%s:/apps/Maizo/boot.dol",root);
    result=f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING);
    if(result!=FR_OK)return 0;
    /* A valid launcher DOL is much larger than an empty placeholder. */
    /* Size alone accepts arbitrary data. Check the DOL text section and entry. */
    if(f_size(&f)>=4096){
        u8 hdr[0xE4];
        UINT got=0;
        result=f_read(&f,hdr,sizeof(hdr),&got);
        if(result==FR_OK && got==sizeof(hdr)){
            u32 off=((u32)hdr[0]<<24)|((u32)hdr[1]<<16)|
                    ((u32)hdr[2]<<8)|hdr[3];
            u32 size=((u32)hdr[0x90]<<24)|((u32)hdr[0x91]<<16)|
                     ((u32)hdr[0x92]<<8)|hdr[0x93];
            u32 entry=((u32)hdr[0xE0]<<24)|((u32)hdr[0xE1]<<16)|
                      ((u32)hdr[0xE2]<<8)|hdr[0xE3];
            result=(off>=sizeof(hdr) && off<f_size(&f) &&
                    size>0 && size<=f_size(&f)-off && entry!=0)
                   ?FR_OK:FR_INVALID_OBJECT;
        }else result=FR_INVALID_OBJECT;
    }else result=FR_INVALID_OBJECT;
    f_close(&f);
    return (result==FR_OK);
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
needle='memcpy((void*)0x93010010, loader_stub, 0x1800);'
assert s.count(needle)==1, "unexpected reset stub copy anchor"
s=s.replace(needle,'MZ_PrepareReturnStub();\n\t'+needle,1)
path.write_text(s)
print("Maizo return stub safety preparation integrated; kernel untouched")
