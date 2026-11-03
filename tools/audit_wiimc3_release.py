#!/usr/bin/env python3
"""Fail closed: experimental WiiMC link probes are not releasable MAIZO builds.

Usage: python3 tools/audit_wiimc3_release.py <source-tree> <boot.dol>
This is a release gate, NOT a hardware playback test.
"""
import pathlib
import sys

def audit(root, dol):
    errors = []
    if not dol.is_file() or dol.stat().st_size == 0:
        errors.append("Missing or empty single boot.dol")
    # Audit the actual linked host source, not just the build-time probe.
    # Previous gate inspected probe_wiimc3_link.py, while all empty
    # callbacks were defined in src/maizo_wiimc3_host.inc.
    host = root / "src/maizo_wiimc3_host.inc"
    if not host.is_file():
        errors.append("Missing WiiMC native host integration source")
    else:
        source = host.read_text(encoding="utf-8")
        markers = [
            "void ShutdownGui(void){}",
            "void SetMPlayerSettings(void){}",
            "bool FindNextFile(bool load){(void)load;return false;}",
            "void SetLastDVDMotorTime(void){}",
            "bool StartDVDMotor(void){return false;}",
            "void SetMplTiled(void){}",
            "void SetMplTiledOff(void){}",
            "void SetInterlace(void){}",
            "void SetInterlaceOff(void){}",
            "void TakeScreenshot(void){}",
            "int DrawMPlayerGui(void){return 0;}",
        ]
        for marker in markers:
            if marker in source:
                errors.append("Unimplemented WiiMC host callback: " + marker)
    probe = root / "tools/probe_wiimc3_link.py"
    if not probe.is_file():
        errors.append("Missing upstream MPlayer/FFmpeg integration probe")
    else:
        source = probe.read_text(encoding="utf-8")
        for archive in ("-lmplayerwii", "-lavformat", "-lavcodec", "-lavutil"):
            if archive not in source:
                errors.append("Missing original WiiMC archive link: " + archive)
    for item in errors:
        print("RELEASE BLOCKED:", item, file=sys.stderr)
    if not errors:
        print("Static release checks passed; hardware and codec playback still require independent verification")
    return int(bool(errors))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: audit_wiimc3_release.py <source-tree> <boot.dol>")
    sys.exit(audit(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])))
