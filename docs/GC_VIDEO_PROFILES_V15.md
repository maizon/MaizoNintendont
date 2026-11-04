# MAIZO GameCube native video profiles v1.5 (experimental)

The pinned FIX94/Nintendont kernel commit c683db301c941a64e6fe5cef6ac079bd1a726074 supports VideoScale and VideoOffset fields. In kernel/Patch.c, video patching sets width = 600 + VideoScale for scale 40..120 (640..720), and VideoOffset -20..20 with origin clamping.

## Implemented
- Y in an individual GameCube game's settings: width / horizontal positioning, original/inherit, CRT 14, CRT 29, LED, custom.
- TV templates via loader video settings X, and from the per-game page.
- Per-game configuration stored separately under apps/MaizoNintendont/profiles/vid_<GameID>.gvc; television presets stored as tv14.gvc, tv29.gvc, tvled.gvc.
- Checked versioned configuration files, reject truncation and invalid settings.
- Geometry-only profile applies without an existing 8-preference game profile. Original GC/widescreen/progressive/other legacy preferences unchanged.
- Approximate on-screen calibration grid; not a live view of the running GameCube game.
- Loader VI width and video mode tests now revert after ~10 seconds if unconfirmed, including left/right width changes.
- No edit to the upstream Nintendont kernel, PS1 runtime, WiiMC code, or controller emulation.

## Not yet implemented
GameCube vertical position, GameCube height scaling, in-game adjustment overlay, custom GX filters, native 240p/288p, universal aspect-ratio correction, simultaneous video playback. The stock Nintendont VI mode patch is not guaranteed to apply for every game; hardware tests are required. TV profiles have no invented fixed CRT geometry and initially inherit global Nintendont values until customized.

## First release gate
The current experimental combined WiiMC-SSLC GPLv3 and Nintendont GPLv2-only binary needs a license audit or separation before redistribution. A successful GitHub Actions compilation is not hardware compatibility certification. Do not publish a binary release until licensing and real Wii regressions are resolved.
