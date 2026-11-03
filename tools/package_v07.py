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
# Ship game-time HID profile at /controllers, not inside apps/Maizo.
controllers=Path("dist/controllers")
controllers.mkdir(parents=True,exist_ok=True)
cfg=Path("assets/controllers/0079_0006.ini")
data=cfg.read_text(encoding="ascii")
assert "VID=0079" in data and "PID=0006" in data
assert "S=6,20" in data and "Power=6,10" in data
shutil.copyfile(cfg,controllers/"0079_0006.ini")
print("Pacote gerado em",out,"e",controllers)
