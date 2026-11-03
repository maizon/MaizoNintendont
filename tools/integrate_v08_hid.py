#!/usr/bin/env python3
"""Maizo HID diagnostics, safe per-device config import and controller profiles.

Works on the original Nintendont v6.504 source after v0.7 integration.
Does not claim to make non-enumerating proprietary receivers work.
"""
from pathlib import Path
import sys
if len(sys.argv)!=2:
    raise SystemExit("usage: integrate_v08_hid.py <nintendont-source>")
root=Path(sys.argv[1])/"loader"
impl=root/"include/maizo_v05_impl.h"
hid=root/"source/HID.c"
pad=root/"source/FPad.c"

def replace_one(s,old,new):
    count=s.count(old)
    if count!=1:raise RuntimeError(f"Expected one anchor, found {count}: {old[:110]!r}")
    return s.replace(old,new,1)

s=impl.read_text()
functions=Path("src/maizo_hid_v08.inc").read_text()
s=replace_one(s,
    "static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)",
    functions+"\nstatic void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)")
s=replace_one(s,"if(focus==9)MZ5_Diagnostics();",
    "if(focus==9)MZ8_TestButtons();")
s=replace_one(s,"if(focus==10)MZ5_Keymapper();",
    "if(focus==10)MZ8_Controllers();")
s=replace_one(s,
    "static void MZ7_Load(void)\n{",
    "static void MZ8_LoadInput(void);\n"
    "static u32 mz8_last_vid=0xFFFFFFFFu,mz8_last_pid=0xFFFFFFFFu;\n"
    "static void MZ7_Load(void)\n{\n"
    "    /* A new connected VID/PID gets its own loader-only buttons. */\n"
    "    if(mz8_last_vid!=MaizoHID_VID||mz8_last_pid!=MaizoHID_PID){\n"
    "        mz8_last_vid=MaizoHID_VID;\n"
    "        mz8_last_pid=MaizoHID_PID;\n"
    "        FPAD_MaizoResetMaps();\n"
    "        mz5_mapper_loaded=0;\n"
    "        MZ5_MapperRead();\n"
    "    }\n"
    "    MZ8_LoadInput();")
# Persist keymapper profiles by device ID, avoid applying buttons learned on
# another physical device. Retain fallback for unknown/no HID identity.
old='snprintf(file,sizeof(file),"keymapper_%d.bin",mz5_map_profile+1);'
assert s.count(old)==2
new=('if(MaizoHID_VID && MaizoHID_PID)\n'
     '            snprintf(file,sizeof(file),"keymapper_%d_%04lX_%04lX.bin",\n'
     '              mz5_map_profile+1,(unsigned long)MaizoHID_VID,\n'
     '              (unsigned long)MaizoHID_PID);\n'
     '        else\n'
     '            snprintf(file,sizeof(file),"keymapper_%d.bin",mz5_map_profile+1);')
s=s.replace(old,new)
impl.write_text(s)

# Ensure a corrupt/oversized controller.ini does not prevent scanning for a
# valid per-device INI and does not write over shared memory at 0x93004000.
s=hid.read_text()
old=('''		res = f_open_char(&f, filenames[i], FA_READ|FA_OPEN_EXISTING);
		if (res == FR_OK)
			break;''')
new=('''		res = f_open_char(&f, filenames[i], FA_READ|FA_OPEN_EXISTING);
		if (res == FR_OK)
		{
			size_t n=(size_t)f_size(&f);
			if(n>=16 && n<=0x900)
				break;
			f_close(&f);
			MaizoHID_ConfigStatus=3; /* invalid size, skip */
			res=FR_DISK_ERR; /* try next candidate */
		}''')
s=replace_one(s,old,new)
# Last no-file branch must preserve status 3 (bad file) when no alternatives.
s=replace_one(s,
    "\t\t// No controller configuration file.\n\t\tMaizoHID_ConfigStatus=2;",
    "\t\t// No valid controller configuration file.\n"
    "\t\tif(MaizoHID_ConfigStatus!=3)MaizoHID_ConfigStatus=2;")
hid.write_text(s)

# Loader-only navigation deadzone/sensitivity with fixed safe bounds.
s=pad.read_text()
s=replace_one(s,
    "#define DELAY_START\t900",
    '''/* Analog navigation only: physical buttons and in-game HID untouched. */
static int mz8_nav_threshold=30;
void FPAD_MaizoSetAnalog(int deadzone,int sensitivity)
{
    int threshold;
    if(deadzone<10)deadzone=10;
    if(deadzone>65)deadzone=65;
    if(sensitivity<70)sensitivity=70;
    if(sensitivity>150)sensitivity=150;
    threshold=deadzone*100/sensitivity;
    if(threshold<8)threshold=8;
    if(threshold>85)threshold=85;
    mz8_nav_threshold=threshold;
}
#define DELAY_START\t900''')
for axis in ("X","Y"):
    # Nintendont uses a nominal 30 when reading analog in all directions.
    for sign in (">","<"):
        old=f"PAD_Stick_{axis} {sign} {'-' if sign=='<' else ''}30"
        new=f"PAD_Stick_{axis} {sign} {'-' if sign=='<' else ''}mz8_nav_threshold"
        s=replace_one(s,old,new)
pad.write_text(s)
print("Maizo HID: safe ini scan, per-device loader keymaps, diagnostics, analog preferences")
