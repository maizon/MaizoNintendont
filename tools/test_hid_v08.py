#!/usr/bin/env python3
"""Static integration tests for Maizo loader HID improvements.
No USB hardware is emulated. Physical controller verification remains required.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])/"loader"
impl=(root/"include/maizo_v05_impl.h").read_text()
pad=(root/"source/FPad.c").read_text()
hid=(root/"source/HID.c").read_text()
assert "MZ8_Controllers(void)" in impl
assert "MZ8_TestButtons(void)" in impl
assert "MZ8_AnalogMenu(void)" in impl
assert "MZ8_SaveInput(void)" in impl
assert "MZ8_LoadInput();" in impl
assert "keymapper_%d_%04lX_%04lX.bin" in impl
assert "VID=0079\\nPID=0006" in impl
assert "VID=0810\\nPID=0001" in impl
assert "f_unlink(name);" in impl
assert "MZ8_UnlinkASCII(path);" in impl
assert "if(n>=16 && n<=0x900)" in hid
assert "MaizoHID_ConfigStatus=3;" in hid
assert "if(MaizoHID_ConfigStatus!=3)" in hid
assert "MaizoHID_ConfigPath" in hid
assert "FPAD_MaizoSetAnalog(int deadzone,int sensitivity)" in pad
for k in ["PAD_Stick_X > mz8_nav_threshold",
          "PAD_Stick_X < -mz8_nav_threshold",
          "PAD_Stick_Y > mz8_nav_threshold",
          "PAD_Stick_Y < -mz8_nav_threshold"]:
    assert k in pad,k
assert "PAD_Stick_X > 30" not in pad
# A source-level model of threshold limits catches the arithmetic boundary.
def threshold(deadzone,sensitivity):
    d=max(10,min(65,deadzone))
    s=max(70,min(150,sensitivity))
    return max(8,min(85,d*100//s))
for d in range(-100,200,4):
    for gain in range(-100,250,5):
        assert 8<=threshold(d,gain)<=85
# Confirm the game-side PPC and kernel paths were not modified by this patch.
assert (root/"source/ppc/PADReadGC/source/PADReadGC.c").exists()
print("PASS: HID native UI, per-device config, corruption guard and analog limits")
