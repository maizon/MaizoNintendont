#!/usr/bin/env python3
"""Package Maizo's in-process, limited AVI RGB video backend and test clip.

Does NOT package WiiMC standalone DOL or pretend to support H264/MP4/MKV.
"""
from pathlib import Path
from shutil import copyfile
import zipfile
base=Path("dist")
old=base/"apps"/"Maizo"
assert (old/"boot.dol").stat().st_size>100000
app=base/"apps"/"MaizoNintendont"
app.mkdir(parents=True,exist_ok=True)
for fn in ("boot.dol","icon.png"):
    copyfile(old/fn,app/fn)
(app/"meta.xml").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<app version="1">
<name>MaizoNintendont</name><coder>Maizon</coder>
<version>1.4-media-nav-preview</version>
<short_description>GameCube + video AVI RGB nativo</short_description>
<long_description>Player AVI RGB24/32 integrado sem audio; H264/MP4 ainda nao suportados.</long_description>
</app>
""",encoding="utf-8")
(app/"README-VIDEO-NATIVO.txt").write_text("""MAIZONINTENDONT - VIDEO NATIVO EXPERIMENTAL (SEM AUDIO)
Motor em processo: formato AVI nao comprimido 24 ou 32-bit (DIB/BI_RGB).
Resolucao maxima 480x360. Fluxo de video numero 00. Requer AVI RGB sem compressao.
Controles: R/L abre ou fecha Media, A pausar/continuar, B sair.\nAo selecionar video, A abre o AVI nativo dentro do Maizo.\nSe a biblioteca ficar vazia, confirme a pasta media/videos na raiz do dispositivo.
USB: utiliza FPAD/HID do Nintendont; receptores nao reconhecidos
continuam sem garantia de suporte.
Nao ha codec WiiMC, MP4, H264, MKV nem reproducao de audio ainda.
Experimente o video de teste em media/videos/maizo_avi_rgb_demo.avi
Converter com ffmpeg:
ffmpeg -i entrada.mp4 -an -vf scale=320:240 -r 12 -c:v rawvideo -pix_fmt bgr24 -f avi video.avi
(versoes do ffmpeg podem exigir -vtag DIB.)
Essa conversao gera arquivos grandes. Formato para testes, nao filmes completos.
Ainda nao testado em Wii fisico.
""",encoding="utf-8")
demo=base/"media"/"videos"/"maizo_avi_rgb_demo.avi"
assert demo.stat().st_size>100000
out=base/"MaizoNintendont-v1.4-MEDIA-NAV-FIX-PREVIEW.zip"
with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,
                     compresslevel=6) as z:
    for root in (base/"apps",base/"controllers",base/"media"):
        for f in sorted(root.rglob("*")):
            if f.is_file() and "wiimc" not in f.as_posix().lower():
                z.write(f,f.relative_to(base))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    assert "apps/MaizoNintendont/boot.dol" in z.namelist()
    assert "media/videos/maizo_avi_rgb_demo.avi" in z.namelist()
    assert "apps/wiimc/boot.dol" not in z.namelist()
print("Native AVI video preview bundle:",out,out.stat().st_size)
