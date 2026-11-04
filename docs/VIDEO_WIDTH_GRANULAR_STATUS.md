# MAIZO: granular loader VI width (experimental)

The loader video width now supports native/default or 640 through 720 in steps of two. Left/right in the VI width row changes width immediately; A advances to the next value with the existing timed preview. The stored format remains eight bytes; legacy enum values 1 and 2 decode as 704 and 720. New values 3..43 encode 640..720. Invalid widths are rejected by the video backend.

**Scope:** This adjusts the MAIZO loader's analog VI width, **not** the GameCube game's render size, game viewport, position, overscan, or aspect ratio. Per-game viewport manipulation requires separate Nintendont kernel-side investigation and hardware validation; no claim of that functionality is made here. Changing VI geometry may affect CRT overscan. The immediate left/right preview is not time-limited; B+X on the game list bypasses saved mode on next startup.

**Unimplemented from requested roadmap:** in-game per-title X/Y positioning and scaling, real-time in-game overlay, TV profiles, in-game recovery, comprehensive USB HID support, 240p/288p modes, PS1/WiiMC hardware validation. Existing loader-only video preview remains time-limited for A-triggered mode changes.
