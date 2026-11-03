#!/usr/bin/env python3
"""Package independently licensed official WiiMC-SSLC v3.0.0-2024 as
apps/wiimc (its required data path), plus Maizo's separate DOL runtime.
WiiMC remains unchanged upstream GPLv3 code, not linked to Nintendont.
"""
from pathlib import Path
from shutil import copytree,copyfile
import sys,zipfile
if len(sys.argv)!=2:
    raise SystemExit("usage: package_v11.py <extracted-official-WiiMC-7z>")
base=Path(sys.argv[1]).resolve()
choices=[p for p in base.rglob("boot.dol")
         if p.parent.name.lower()=="wiimc" and
            p.parent.parent.name.lower()=="apps"]
if len(choices)!=1:
    raise SystemExit(f"Expected one apps/wiimc/boot.dol; found {len(choices)}")
wiimc=choices[0].parent
if not wiimc.is_relative_to(base):
    raise SystemExit("unsafe upstream path")
if not 100000<choices[0].stat().st_size<12*1024*1024:
    raise SystemExit("unexpected WiiMC DOL size")
if choices[0].read_bytes()[:0xe4]==b'\x00'*0xe4:
    raise SystemExit("not a DOL image")
out=Path("dist")
app=out/"apps"/"MaizoNintendont"
app.mkdir(parents=True,exist_ok=True)
old=out/"apps"/"Maizo"
for name in ("boot.dol","icon.png"):
    copyfile(old/name,app/name)
(app/"meta.xml").write_text('''<?xml version="1.0" encoding="UTF-8"?>
<app version="1">
  <name>MaizoNintendont</name><coder>Maizon</coder><version>1.1-CI</version>
  <short_description>GC GX e Media Center externo WiiMC-SSLC</short_description>
  <long_description>Home Aurora, config unificada, USB HID, GUI e player WiiMC.</long_description>
</app>
''',encoding="utf-8")
copytree(wiimc,out/"apps"/"wiimc",dirs_exist_ok=True)
folder=app/"modules"/"wiimc-sslc"
folder.mkdir(parents=True,exist_ok=True)
(folder/"module.ini").write_text('''[maizo-module]
schema=1
id=wiimc-sslc
name=WiiMC-SSLC
kind=external-homebrew
entry=/apps/wiimc/boot.dol
features=video,audio
version=3.0.0-2024
upstream=https://github.com/SuperrSonic/WiiMC-SSLC
''',encoding="utf-8")
(app/"README-MODULOS.txt").write_text('''Maizo 1.1 - instalacao: copie a pasta apps/ e controllers/
para a raiz de um cartao SD/USB FAT32.
WiiMC-SSLC original em apps/wiimc/ com arquivos de recursos originais.
A/B: menu Media abre videos e audio no aplicativo WiiMC independente.
A interface do player sera a do WiiMC. Ao sair do WiiMC, use HBC/menu
para abrir Maizo novamente; retorno automatico nao esta verificado.
Outros modulos: apps/MaizoNintendont/modules/<id>/boot.dol
(IDs minusculos a-z, 0-9, _ ou -; executaveis Wii .dol validos).
A mudanca de video do loader nao altera a resolucao dos jogos GameCube.
Em caso de tela preta por modo de video, segure B+X na lista de jogos,
ou apague apps/MaizoNintendont/video11.bin do SD/USB.
Nao declare compatibilidade com Wii fisico sem teste.
WiiMC-SSLC GPLv3: https://github.com/SuperrSonic/WiiMC-SSLC
Nintendont: https://github.com/FIX94/Nintendont
''',encoding="utf-8")
(out/"SOURCE-WIIMC.txt").write_text(
    "WiiMC-SSLC v3.0.0-2024, GPLv3; "
    "https://github.com/SuperrSonic/WiiMC-SSLC/tree/v3.0.0-2024\n",
    encoding="utf-8")
# Keep the official standalone WiiMC resource tree intact (do not strip assets).
zip_path=out/"MaizoNintendont-v1.1-WiiMC-SD-CI.zip"
with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_DEFLATED,
                     compresslevel=6) as z:
    for root in (out/"apps",out/"controllers"):
        for p in sorted(root.rglob("*")):
            if p.is_file():
                z.write(p,p.relative_to(out))
    z.write(out/"SOURCE-WIIMC.txt","SOURCE-WIIMC.txt")
with zipfile.ZipFile(zip_path) as z:
    bad=z.testzip()
    if bad:raise SystemExit(f"corrupt zip: {bad}")
    assert "apps/MaizoNintendont/boot.dol" in z.namelist()
    assert "apps/wiimc/boot.dol" in z.namelist()
print("WiiMC-SSLC original separado:",choices[0].stat().st_size,"bytes")
print("Pacote Maizo v1.1 com WiiMC:",zip_path,zip_path.stat().st_size)
