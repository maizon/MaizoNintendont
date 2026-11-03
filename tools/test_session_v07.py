#!/usr/bin/env python3
"""Host checks for Maizo session code transformation (Wii test still needed)."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
menu=(root/"source/menu.c").read_text()
impl=(root/"include/maizo_v05_impl.h").read_text()
assert impl.count("static void MZ7_SaveSession(const gameinfo *g)")==1
assert impl.count("static int MZ7_RestoreSession(const gameinfo *games,int count)")==1
assert impl.count('#define MZ7_SESSION_SIZE 40')==1
assert 'b[39]!=MZ7_SessionChecksum(b)' in impl
assert 'f_size(&f)!=sizeof(b)' in impl
assert 'mz5_query[24]=0;' in impl
assert 'b[38]!=(unsigned char)(UseSD?0:1)' in impl
assert menu.count("MZ7_SaveSession(&gi[idx]);")==1
assert menu.count("MZ7_RestoreSession(gi,gamecount);")==1
assert menu.index("MZ7_SaveSession(&gi[idx]);")<menu.index("// Free allocated memory in the game list.")
assert menu.index("MZ7_RestoreSession(gi,gamecount);")<menu.index("MZ7_SaveSession(&gi[idx]);")
assert 'MZ7_RestoreSession(gi,gamecount)' in menu[menu.index("static int SelectGame(void)"):menu.index("bool SelectDevAndGame(void)")]
print("PASS: session snapshot and restoration hooks; Wii behavior unverified")
