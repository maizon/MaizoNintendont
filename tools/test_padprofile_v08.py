#!/usr/bin/env python3
"""Pad visual profile assertions; cannot emulate physical USB reconnection."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
s=(root/"include/maizo_v05_impl.h").read_text()
assert "static void MZ8_LoadPadProfile(void)" in s
assert "static void MZ8_SavePadProfile(void)" in s
assert "static void MZ8_ChoosePadDefault(void)" in s
assert "static void MZ8_ProfilePreview(int profile)" in s
assert "pad_%04lX_%04lX.bin" in s
assert "f_size(&f)==sizeof(b)" in s
assert "mz8_prompt_text_mode^=1;" in s
assert "mz7_pad=focus;MZ7_Save();MZ8_SavePadProfile();break;" in s
assert "MZ8_LoadPadProfile();" in s
assert "if(mz8_prompt_text_mode||profile<0" in s
assert "mz7_pad=1; /* Sony */" in s
assert "mz7_pad=2; /* Microsoft */" in s
assert "MZ8_ProfilePreview(focus);" in s
print("PASS: hardware-identity-aware visual profiles and selectable glyph preview")
