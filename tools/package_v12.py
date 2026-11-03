#!/usr/bin/env python3
"""Package native in-process media preview without bundling standalone WiiMC.
The WiiMC video/audio decoder has NOT been ported into Maizo yet.
"""
from pathlib import Path
from shutil import copyfile
import zipfile
base=Path("dist")
legacy=base/"apps"/"Maizo"
assert (legacy/"boot.dol").stat().st_size>100000
app=base/"apps"/"MaizoNintendont"
app.mkdir(parents=True,exist_ok=True)
for fn in ("boot.dol","icon.png"):
    copyfile(legacy/fn,app/fn)
(app/"meta.xml").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<app version="1">
<name>MaizoNintendont</name><coder>Maizon</coder>
<version>1.1-native-module-preview</version>
<short_description>GameCube Aurora - prototipo de modulo de midia</short_description>
<long_description>Fotos PNG nativas, backend WiiMC de video/audio ainda nao integrado.</long_description>
</app>
""",encoding="utf-8")
(app/"README-ESTADO.txt").write_text("""PROTOTIPO DE MODULOS NATIVOS - NAO E O WIIMC INTEGRADO
Na versao atual, fotos PNG abrem dentro da interface Maizo.
Video e audio precisam que os decodificadores MPlayer/FFmpeg do WiiMC-SSLC
sejam adaptados para o ABI de modulos em processo do Maizo.
Nao ha .dol launcher; nao use pasta apps/wiimc/ como modulo do Maizo.
Controles usam FPAD do Nintendont, inclusive USB HID reconhecidos.
Nenhuma garantia de funcionamento com TODOS os controles USB existentes:
cada modelo precisa enumerar e apresentar relatorio HID valido para o loader.
Nao testado em Wii fisico.
""",encoding="utf-8")
out=base/"MaizoNintendont-v11-native-modules-PREVIEW.zip"
with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
    for base_dir in (base/"apps",base/"controllers"):
        for f in sorted(base_dir.rglob("*")):
            if f.is_file() and "wiimc" not in f.as_posix().lower():
                z.write(f,f.relative_to(base))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert "apps/MaizoNintendont/boot.dol" in z.namelist()
    assert "apps/wiimc/boot.dol" not in z.namelist()
print("Preview created; native image module only, WiiMC codec integration outstanding:",out)
