#!/usr/bin/env python3
"""Compile and execute the EXACT production Maizo DOL-header validator on host.

No Wii hardware is emulated: checks malformed DOL safety, not actual returning.
"""
from pathlib import Path
import subprocess
import tempfile

src=Path(__file__).with_name("integrate_v07_return.py").read_text(encoding="utf-8")
start=src.index("static u32 MZ_DolWord(")
end=src.index("static int MZ_RootHasDol(",start)
funcs=src[start:end]
assert "MZ_DolHeaderValid" in funcs
assert "f_size" not in funcs
assert "MZ_DolWord" in funcs

harness=r"""
#include <stdint.h>
#include <string.h>
#include <stdio.h>
typedef uint8_t u8;
typedef uint32_t u32;

""" + funcs + r"""
static void put(u8 *h, unsigned int off, u32 v){
    h[off]=(u8)(v>>24);
    h[off+1]=(u8)(v>>16);
    h[off+2]=(u8)(v>>8);
    h[off+3]=(u8)v;
}
static void basic(u8 *h){
    memset(h,0,0xE4);
    put(h,0x00,0x100);
    put(h,0x48,0x80004000u);
    put(h,0x90,0x100);
    put(h,0xE0,0x80004004u);
}
#define CHECK(n,condition) do {if(!(condition)){fprintf(stderr,"case %s failed\n",n);return 1;}} while(0)
int main(void){
    u8 hdr[0xE4];
    basic(hdr);
    CHECK("normal Wii DOL",MZ_DolHeaderValid(hdr,4096));
    CHECK("short file",!MZ_DolHeaderValid(hdr,2048));
    CHECK("32MiB cap",!MZ_DolHeaderValid(hdr,0x02000001u));
    put(hdr,0xE0,0x80009000u);
    CHECK("bad entry",!MZ_DolHeaderValid(hdr,4096));
    put(hdr,0xE0,0);
    CHECK("zero entry",!MZ_DolHeaderValid(hdr,4096));
    basic(hdr);
    put(hdr,0x00,4090);
    CHECK("truncated segment",!MZ_DolHeaderValid(hdr,4096));
    basic(hdr);
    put(hdr,0x48,0xC0004000u);
    CHECK("uncached address rejected",!MZ_DolHeaderValid(hdr,4096));
    basic(hdr);
    put(hdr,0x48,0x817FFFF0u);
    put(hdr,0xE0,0x817FFFF0u);
    CHECK("MEM1 overrun",!MZ_DolHeaderValid(hdr,4096));
    basic(hdr);
    put(hdr,0x1C,0x600);
    put(hdr,0x64,0x94000000u);
    put(hdr,0xAC,0x20);
    CHECK("bad data segment",!MZ_DolHeaderValid(hdr,4096));
    basic(hdr);
    put(hdr,0x00,0);
    put(hdr,0x48,0);
    put(hdr,0x90,0);
    put(hdr,0x04,0x120);
    put(hdr,0x4C,0x90006000u);
    put(hdr,0x94,0x80);
    put(hdr,0xE0,0x90006010u);
    CHECK("valid second MEM2 text",MZ_DolHeaderValid(hdr,8192));
    puts("PASS: compiled production DOL parser verified against malformed sections and entry points");
    return 0;
}
"""
with tempfile.TemporaryDirectory() as td:
    source=Path(td)/"dol_validation.c"
    output=Path(td)/"dol_validation"
    source.write_text(harness,encoding="utf-8")
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror",
                    str(source),"-o",str(output)],check=True)
    subprocess.run([str(output)],check=True)
