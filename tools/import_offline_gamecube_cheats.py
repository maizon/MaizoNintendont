#!/usr/bin/env python3
"""Download public Gecko TXT archive onto an SD/USB drive for offline Wii use.

Does not change the Wii NAND or modify existing codes by default. This is an
optional USER-RUN importer, not a redistributed third-party cheats package.
Source: https://github.com/SpaceXCheeseWheel/GeckoArchive
"""
import argparse
import io
from pathlib import Path, PurePosixPath
import re
import tempfile
import os
import urllib.request
import zipfile

ARCHIVE="https://github.com/SpaceXCheeseWheel/GeckoArchive/archive/refs/heads/main.zip"
ID=re.compile(r"G[A-Z0-9]{5}\.txt\Z")
LIMIT=192*1024
ZIP_LIMIT=32*1024*1024

def valid_txt(data, gameid):
    if not 20<=len(data)<LIMIT:return False
    lines=data.decode("utf-8-sig","replace").splitlines()
    if not lines or lines[0].strip()!=gameid:return False
    return any(re.fullmatch(r"[0-9A-Fa-f]{8} [0-9A-Fa-f]{8}",line.strip())
               for line in lines[1:])

def unpack_archive(archive,drive,overwrite=False):
    root=Path(drive)
    if not root.is_dir():
        raise ValueError("storage path must be an existing mounted directory")
    output=root/"txtcodes"
    output.mkdir(parents=True,exist_ok=True)
    count=skipped=0
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        members=z.infolist()
        if len(members)>10000:raise ValueError("archive has too many entries")
        for entry in members:
            p=PurePosixPath(entry.filename)
            if p.parent.name!="codes" or not ID.fullmatch(p.name):
                continue
            if entry.file_size>LIMIT or entry.file_size<20:
                skipped+=1
                continue
            gameid=p.name[:-4]
            dest=output/p.name
            if dest.exists() and not overwrite:
                skipped+=1
                continue
            data=z.read(entry)
            if not valid_txt(data,gameid):
                skipped+=1
                continue
            fd,tmp=tempfile.mkstemp(prefix=".maizo_",dir=output)
            try:
                with os.fdopen(fd,"wb") as f:f.write(data)
                os.replace(tmp,dest)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            count+=1
    return count,skipped

def main():
    p=argparse.ArgumentParser(description="Install optional GameCube Gecko TXT lists to USB/SD /txtcodes")
    p.add_argument("drive",help="mounted drive root, e.g. /storage/XXXX-XXXX")
    p.add_argument("--overwrite",action="store_true",help="replace existing TXT after validating the download")
    a=p.parse_args()
    req=urllib.request.Request(ARCHIVE,headers={"User-Agent":"MaizoNintendont/1.0"})
    with urllib.request.urlopen(req,timeout=30) as response:
        data=response.read(ZIP_LIMIT+1)
    if len(data)>ZIP_LIMIT:raise SystemExit("archive too large")
    count,skipped=unpack_archive(data,a.drive,a.overwrite)
    print("GameCube TXT installed:",count,"skipped:",skipped)
    print("Output:",str(Path(a.drive)/"txtcodes"))

if __name__=="__main__":
    main()
