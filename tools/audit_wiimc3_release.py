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
    probe = root / "tools/probe_wiimc3_link.py"
    if probe.exists():
        source = probe.read_text(encoding="utf-8")
        markers = [
            "if(category==99)mplayer_main()",
            "void SetMPlayerSettings(void){}",
            "bool FindNextFile(bool load){(void)load;return false;}",
            "int DrawMPlayerGui(void){return 0;}",
            "bool CacheThreadSuspended(void){return true;}",
            "void ResumeCacheThread(void){}",
        ]
        for marker in markers:
            if marker in source:
                errors.append("Experimental unresolved lifecycle shim: " + marker)
    for item in errors:
        print("RELEASE BLOCKED:", item, file=sys.stderr)
    if not errors:
        print("Static release checks passed; hardware and codec playback still require independent verification")
    return int(bool(errors))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: audit_wiimc3_release.py <source-tree> <boot.dol>")
    sys.exit(audit(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])))
