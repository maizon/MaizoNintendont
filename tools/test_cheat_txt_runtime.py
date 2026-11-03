#!/usr/bin/env python3
"""Compile ACTUAL Gecko TXT validator from production with adversarial samples."""
from pathlib import Path
import subprocess
import tempfile

src=Path("tools/integrate_v07_cheats.py").read_text(encoding="utf-8")
a=src.index("static bool MZ7_ValidRemoteTXT(")
b=src.index("static bool MZ7_DownloadCheatTXT(",a)
func=src[a:b]
assert "isxdigit" in func
assert "memcmp(data+start,id,6)" in func
assert "MZ7_MAX_TXT" in func
harness=r'''
#include <ctype.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint8_t u8;
#define MZ7_MAX_TXT (192u*1024u)
''' + func + r'''
#define CHECK(label,test) do {if(!(test)){fprintf(stderr,"FAIL %s\n",label);return 1;}}while(0)
int main(void){
    const char *good="GALE01\nSuper Smash Bros Melee\n\nCheat\n041C3374 38030000\n";
    const char *no_codes="GALE01\nGame name\nError: no codes found\n";
    const char *html="<html><head></head><body>error</body></html>\n";
    const char *wrong="GMSE01\nMelee\n\nHack\n041C3374 38030000\n";
    const char *invalid="GALE01\nMelee\n\nHack\n041C337X 38030000\n";
    const char *junk="GALE01\nMelee\n\nHack\n041C3374 38030000 NOT A CODE\n";
    const char *bom="\xef\xbb\xbf""GALE01\r\nMelee\r\n\r\nHack\r\n041C3374 38030000\r\n";
    CHECK("valid",MZ7_ValidRemoteTXT((const u8*)good,(unsigned int)strlen(good),"GALE01"));
    CHECK("valid BOM/CRLF",MZ7_ValidRemoteTXT((const u8*)bom,(unsigned int)strlen(bom),"GALE01"));
    CHECK("no codes",!MZ7_ValidRemoteTXT((const u8*)no_codes,(unsigned int)strlen(no_codes),"GALE01"));
    CHECK("HTML error",!MZ7_ValidRemoteTXT((const u8*)html,(unsigned int)strlen(html),"GALE01"));
    CHECK("wrong ID",!MZ7_ValidRemoteTXT((const u8*)wrong,(unsigned int)strlen(wrong),"GALE01"));
    CHECK("invalid hex",!MZ7_ValidRemoteTXT((const u8*)invalid,(unsigned int)strlen(invalid),"GALE01"));
    CHECK("fake suffix",!MZ7_ValidRemoteTXT((const u8*)junk,(unsigned int)strlen(junk),"GALE01"));
    {const char embedded[]="GALE01\nMelee\n\nHack\n041C3374 38030000\n\0<html>";
     CHECK("embedded NUL",!MZ7_ValidRemoteTXT((const u8*)embedded,sizeof(embedded)-1,"GALE01"));}
    CHECK("empty",!MZ7_ValidRemoteTXT((const u8*)good,0,"GALE01"));
    puts("PASS: compiled production Gecko TXT validation (9 cases)");
    return 0;
}
'''
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/"cheat.c"
    exe=Path(tmp)/"cheat"
    p.write_text(harness,encoding="utf-8")
    subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror",
                    str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
