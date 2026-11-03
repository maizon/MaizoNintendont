#!/usr/bin/env python3
"""Prioritize verified GeckoArchive game-ID paths over legacy RC24 endpoints."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
old=('        "https://codes.rc24.xyz/txt.php?txt=%s",\n'
     '        "https://raw.githubusercontent.com/SpaceXCheeseWheel/GeckoArchive/main/codes/%s.txt",')
new=('        "https://raw.githubusercontent.com/SpaceXCheeseWheel/GeckoArchive/main/codes/%s.txt",\n'
     '        "https://codes.rc24.xyz/txt.php?txt=%s",')
assert s.count(old)==1,"Gecko fallback anchor changed"
s=s.replace(old,new,1)
old="Servidor HTTP %u; fontes alternativas indisponiveis."
new="HTTP %u na fonte Gecko; verifique TLS ou use TXT offline."
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print("GeckoArchive verified /codes/GALE01.txt and /codes/GMSE01.txt now first")
