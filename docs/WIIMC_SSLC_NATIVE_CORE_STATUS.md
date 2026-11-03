# Maizo — Media R1 fix + WiiMC-SSLC core integration gate

**Release candidate status: navigation bug fixed in source and compiled in CI.
WiiMC-SSLC decoder engine is NOT integrated.** Do not call this a completed
WiiMC player until it plays video and audio inside the same process on Wii.

## Bug on physical Wii (R/R1 blank screen)

Reproduced from the generated UI control flow, not yet hardware-retested:
\`UpdateGameSelectMenu()\` toggled \`mz11_dashboard\` and returned **before**
calling \`MZ5_DrawLibrary()\`. \`SelectGame()\` then called
\`GRRLIB_Render()\`, leaving just the pre-cleared backdrop visible.

Two defects contributed to the reported behavior:

1. The R/L and Media navigation branches return early but did not call
   \`MZ11_DrawMedia()\` explicitly. Now draw the selected panel before return.
2. The outer event loop called \`FPAD_Cancel(0)\` before checking
   \`!mz11_dashboard\`. That changes FPAD's \`SLock\` even if the rest
   of \`&&\` evaluates false, **swallowing B** before Media can handle it.
   Now check dashboard/mode first, and only then call \`FPAD_Cancel(0)\`.

Also prefer the user's active SD/USB device in \`MZ11_MediaScan()\`, falling
back to the other mounted device. When switching to Media, reset browser to
the current category's root so an invalid prior path cannot blank the UI.

## Installation and test (physical Wii required)

Unpack the preview ZIP to FAT32 root, preserving:
- \`apps/MaizoNintendont/boot.dol\` (also legacy \`apps/Maizo/boot.dol\`)
- \`media/videos/maizo_avi_rgb_demo.avi\`
- \`controllers/0079_0006.ini\`

Enter game list, press R1 once; the Media Center should appear, not a blank
backdrop. A opens the bundled 3-second uncompressed RGB24 AVI silent clip.
Press B to return to Media, then B to return to Games. R1 toggles back.
Changing categories with left/right must redraw. Repeat with controller USB.

Video without audio in the AVI preview is not evidence of WiiMC decoding.
The test clip is uncompressed (large files). No MP4, H.264, HEVC, MP3,
subtitles, or general movie support is claimed.

## Why WiiMC cannot just be called as an in-process function

WiiMC-SSLC source:
https://github.com/SuperrSonic/WiiMC-SSLC

- \`source/wiimc.cpp:InitMPlayer()\` requires the WiiMC app path, resources,
  subtitle fonts, device threads, its own MPlayer and cache threads.
- \`source/wiimc.cpp:LoadMPlayerFile()\` uses \`loadedFile\`,
  \`controlledbygui\`, stream helpers, asynchronous state, and file devices.
- \`source/mplayer/mplayer.c:mplayer_main()\` initializes MPlayer options,
  the Gekko video output (\`vo=gekko\`) and audio output (\`ao=gekko\`).
- \`source/mplayer/osdep/gx_supp.c\` manages GX state directly.
- \`source/mplayer/Makefile\` builds \`libmplayerwii.a\` plus FFmpeg archives.
- The whole WiiMC-SSLC repository declares GPLv3; the Nintendont loader
  has GPLv2-only source notices. Linking code into a single distributed
  executable requires an actual license compatibility audit and possibly
  permissions. The MPlayer parts are GPLv2-or-later, but that does not
  automatically authorize linking the complete WiiMC-SSLC source tree.

A **real** compatible module must compile the reusable permitted codec
sources into a Maizo-owned runtime, replace or coordinate GX/DSP/IOS
ownership, adapt SD/USB filesystems, map WiiMC playback controls through
Maizo FPAD/HID, ensure \`B\` stops threads and releases all memory, then
return to the existing GX menu **without restarting**.

The WiiMC-SSLC \`boot.dol\` is neither embedded nor chainloaded by this
preview; copying that binary would not implement the requested module.

## HID limitations

Media uses Nintendont's normalized FPAD pipeline, including supported USB
HID configurations and remaps. That does not prove support for *all* wired
and wireless USB controllers. Unsupported report descriptors/receivers
still need a device-specific HID parser and physical test on the Wii.

## Validation

Generated-source static checks plus devkitPPC GitHub Actions compilation
are required before publishing a candidate ZIP. Real playback, GX/PCM
ownership, and full USB compatibility remain subject to **physical Wii
testing**. If either core licensing or build compatibility fails, do not
represent standalone DOL booting as a fallback to a native module.
