#!/usr/bin/env python3
"""Package a homebrew-directory structure without changing Nintendont kernel."""
from pathlib import Path
import shutil
from cairosvg import svg2png
out=Path("dist/apps/Maizo")
out.mkdir(parents=True,exist_ok=True)
src=Path("source/nintendont/boot.dol")
if not src.exists() or src.stat().st_size==0:
    raise SystemExit("Faltando executavel Nintendont")
shutil.copyfile(src,out/"boot.dol")
(out/"meta.xml").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<app version="1">
  <name>Maizo Home</name>
  <coder>Maizon</coder>
  <version>0.7</version>
  <release_date>20261102000000</release_date>
  <short_description>GameCube Loader para Wii</short_description>
  <long_description>Biblioteca Home e grade grafite com navegacao USB HID.</long_description>
</app>
""",encoding="utf-8")
svg=Path("assets/icons/gamepad-2.svg").read_text().replace("currentColor","#E6E8ED")
svg2png(bytestring=svg.encode("utf-8"),
        write_to=str(out/"icon.png"),output_width=128,output_height=48)
print("Pacote gerado em",out)
