#!/usr/bin/env python3
"""Read-only module discovery in unified settings; no untrusted code execution."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
anchor="static void MZ5_QuickMenu("
assert s.count(anchor)==1
registry=Path("src/maizo_v11_modules.inc").read_text()
s=s.replace(anchor,registry+"\n"+anchor,1)
settings=Path("src/maizo_v11_settings.inc").read_text()
assert "MZ11_ScanModules();" in settings
p.write_text(s)
print("Maizo module discovery registry installed")
