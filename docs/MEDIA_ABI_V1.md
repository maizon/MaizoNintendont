# Maizo — media module ABI v1 (prototype, not WiiMC integrated)

## Product requirement (correction of the former v1.1)
WiiMC-SSLC **must not** be run as a separate Wii \`.dol\` application.
Media decoding, video output, sound and gamepad operations must be hosted
**inside the running Maizo GX frontend**. Pressing B must return to the
Maizo library, without reinitializing the console or opening WiiMC's UI.

The previous \`MZ11_BootDol\` path is explicitly NOT compliant. It is not
called by this experimental build, and the WiiMC \`.dol\` is not packaged.

## Contract: \`maizo_media_abi_v1.h\`
An in-process native module provides version, capabilities, and lifecycle:
\`initialize(host) -> open(path) -> tick()/control() -> close() -> shutdown()\`.

Input is normalized into actions by the **Maizo Nintendont FPAD adapter**,
rather than being consumed by WiiMC's Wii Remote / GC-only UI. Registered
backends advertise only capabilities that actually exist. The PNG photo
viewer is the reference built-in module, integrated with the Maizo menu.

**External \`.rel\`/ELF plugin loading is not implemented.** A future
loader will need PPC relocations, symbol resolution, import permissions,
memory isolation, integrity checks, controlled teardown, and ABI version
compatibility. The ABI source is *not* proof of runtime \`.rel\` support.

## Porting the WiiMC-SSLC engine (unfinished)
Source: https://github.com/SuperrSonic/WiiMC-SSLC

WiiMC uses MPlayer/FFmpeg \`libmplayerwii.a\` together with its own
\`AUDIO\`, GX renderer, driver wrappers, threading, memory allocator,
device mounts and platform hooks. A valid in-process port must:

1. Isolate decoder/demux/core routines from WiiMC \`wiimc.cpp\` GUI/main.
2. Reconcile WiiMC's toolchain, \`libogc\`, \`mplayer\`, libav dependencies,
   and the Nintendont loader's graphics/FreeType/audio memory ownership.
3. Move video frame presentation into the Maizo GX renderer and audio PCM
   playback into a single audio service (no double ownership of DSP).
4. Route all actions through \`MZ_MediaInput\` (including HID); do not call
   WiiMC's original gamepad handlers to operate the GUI.
5. Expose video/audio capabilities ONLY after real implementation and tests.
6. Preserve licensing: WiiMC-SSLC is GPL-3.0, Nintendont source has
   GPL-2.0-only portions. Review combined distribution compatibility
   **before** merging/linking this code; separate executables are not the
   requested solution.
7. Measure memory usage, video timing, sound synchronization, and exception
   recovery on a physical Wii.

## HID compatibility
Nintendont's \`FPAD_Update\` merges PAD, Wii U, Classic, and **recognized**
USB HID reports. This is not a universal USB HID driver: XInput receivers,
composite Twin USB receiver (VID 0810 PID 0001), and arbitrary wireless
reports may still fail. True broad support requires per-device HID parsing,
report descriptor/endpoint capture, hotplug, binding, navigation tests,
and a Wii hardware test matrix. Do not promise 100%.

## What the prototype demonstrably provides
- one unified settings page;
- native input API wiring to Nintendont FPAD;
- in-process PNG image module;
- no WiiMC standalone launch from Media;
- independent loader video mode settings from previous candidate.

**What it does not provide:** WiiMC video/audio playback within Maizo,
external dynamic native media module loading, full HID compatibility,
or verification on physical Wii. It is not the requested Final build.
