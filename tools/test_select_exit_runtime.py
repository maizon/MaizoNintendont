#!/usr/bin/env python3
"""Compile ACTUAL return-routing C and simulate stub, FAT, ES, and HID profile.

A successful host test DOES NOT prove the game exits on real Wii hardware.
"""
from pathlib import Path
import re
import subprocess
import tempfile

src = Path("tools/integrate_v07_return.py").read_text(encoding="utf-8")
start = src.index("static void MZ_PrepareReturnStub(void)")
end = src.index("\n}\n'''", start) + 2
production = src[start:end]
assert production.count("MZ_RETURN_TITLE_OFFSET") == 8
assert "MZ_RootHasDol(root)" in production
assert "MZ_ParseReturnTitle(root,&title)" in production
# The previous code checked FAT files AFTER an earlier CloseDevices.
assert "s.replace(unmount,'\\tMZ_PrepareReturnStub();\\n'+unmount,1)" in src
assert "s.replace(needle,'MZ_PrepareReturnStub()" not in src

profile = Path("assets/controllers/0079_0006.ini").read_text(encoding="ascii")
def get(key):
    values = re.findall(r"^" + re.escape(key) + r"=([^\r\n]+)$", profile, re.M)
    if len(values) != 1:
        raise AssertionError(f"expected exactly one {key}")
    return values[0]
assert get("VID") == "0079" and get("PID") == "0006"
assert get("S") == "6,20" and get("Power") == "6,10"
assert get("S") != get("Power"), "Start MUST NOT exit the game"
offset, mask = get("Power").split(",")
assert int(offset, 16) == 6 and int(mask, 16) == 16

harness = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;
#define MZ_RETURN_TITLE_OFFSET 0xE62
#define gprintf(...) ((void)0)
static u8 loader_stub[0x1C00];
static int primary_usb,sd_dol,usb_dol,sd_cfg,usb_cfg,views,read_sd,read_usb;
static const u64 TARGET=0x000100014D5A4F37ULL;
static const char *GetRootDevice(void){return primary_usb?"usb":"sd";}
static int isusb(const char *r){return strcmp(r,"usb")==0;}
static int MZ_RootHasDol(const char *r){
    if(isusb(r)){read_usb++;return usb_dol;}
    read_sd++;return sd_dol;
}
static int MZ_ParseReturnTitle(const char *r,u64 *id){
    int valid=isusb(r)?usb_cfg:sd_cfg;
    if(valid)*id=TARGET;
    return valid;
}
static int ES_GetNumTicketViews(u64 id,u32 *v){
    if(id!=TARGET||views<0)return -1;
    *v=(u32)views;
    return 0;
}
''' + production + r'''
#define CHECK(s,x) do {if(!(x)){fprintf(stderr,"FAILED %s\n",s);return 1;}}while(0)
static void reset(void){
    memset(loader_stub,0x23,sizeof(loader_stub));
    memcpy(loader_stub+4,"STUBHAXX",8);
    primary_usb=sd_dol=usb_dol=sd_cfg=usb_cfg=0;
    views=1;read_sd=read_usb=0;
}
static int target_equals(void){
    static const int pos[]={0,1,8,9,4,5,12,13};
    unsigned int i;
    for(i=0;i<8;i++)
        if(loader_stub[MZ_RETURN_TITLE_OFFSET+pos[i]]!=(u8)(TARGET>>(56-8*i)))
            return 0;
    return 1;
}
int main(void){
    u8 old[sizeof(loader_stub)];
    reset();
    sd_dol=sd_cfg=1;
    memcpy(loader_stub+4,"NOTASTUB",8);
    memcpy(old,loader_stub,sizeof(old));
    MZ_PrepareReturnStub();
    CHECK("no STUBHAXX",memcmp(old,loader_stub,sizeof(old))==0);
    CHECK("missing stub bypasses FAT",read_sd==0&&read_usb==0);

    reset();memcpy(old,loader_stub,sizeof(old));
    MZ_PrepareReturnStub();
    CHECK("missing config",memcmp(old,loader_stub,sizeof(old))==0);

    reset();sd_dol=sd_cfg=1;views=0;
    memcpy(old,loader_stub,sizeof(old));MZ_PrepareReturnStub();
    CHECK("no ticket",memcmp(old,loader_stub,sizeof(old))==0);

    reset();sd_dol=sd_cfg=1;views=-1;
    memcpy(old,loader_stub,sizeof(old));MZ_PrepareReturnStub();
    CHECK("ES failure",memcmp(old,loader_stub,sizeof(old))==0);

    reset();sd_dol=1;usb_dol=usb_cfg=1;MZ_PrepareReturnStub();
    CHECK("USB fallback",target_equals()&&read_sd==1&&read_usb==1);

    reset();primary_usb=1;sd_dol=sd_cfg=1;MZ_PrepareReturnStub();
    CHECK("SD fallback",target_equals()&&read_usb==1&&read_sd==1);

    reset();sd_dol=sd_cfg=1;usb_dol=usb_cfg=1;MZ_PrepareReturnStub();
    CHECK("SD primary",target_equals()&&read_sd==1&&read_usb==0);

    puts("PASS: production stub router compiled and simulated with FAT/ES");
    return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    c = Path(td) / "select_return.c"
    exe = Path(td) / "select_return"
    c.write_text(harness, encoding="utf-8")
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror",
                    str(c),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
