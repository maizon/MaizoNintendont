#!/usr/bin/env python3
"""Static regression checks for PS1 terminal breadcrumbs."""
from pathlib import Path
src = (Path(__file__).resolve().parents[1] / "src/maizo_ps1_libretro_runtime.inc").read_text()
for stage in ("retro-load-game-failed", "no-video-after-600-frames", "normal-exit", "shutdown-requested"):
    assert f'MZPS1_TraceStage(image_path,"{stage}")' in src, stage
assert src.index('MZPS1_TraceStage(image_path,"retro-load-game-failed")') < src.index('result=-6;goto cleanup;')
assert src.index('MZPS1_TraceStage(image_path,"normal-exit")') < src.index('MZMC_FatBridgeUninstall(usb);')
print("PASS: PS1 terminal diagnostics")
