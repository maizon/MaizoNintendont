# Licensing review — MAIZO / WiiMC-SSLC 3.0 (NOT CLEARED)

Status: **BLOCKED FOR REDISTRIBUTION** pending copyright-holder permission
or an independently reviewed compatible licensing basis.

## Identified components

- Upstream Nintendont loader, e.g. `FIX94/Nintendont/loader/source/menu.c`
  and `loader/source/main.c`, have copyright notices specifying the **GNU
  General Public License version 2**, without an "or later" grant.
- Original WiiMC-SSLC 3.0 repository `SuperrSonic/WiiMC-SSLC` is published
  under **GPL-3.0**. It bundles MPlayer/FFmpeg objects with separate
  applicable licenses and notices.
- Proposed MAIZO build *statically combines* Nintendont GPLv2-only loader
  and WiiMC GPLv3 components into **one linked boot.dol**. The GPLv2-only
  / GPLv3-only combination is generally not redistributable under a
  single mutually compatible license without additional permission.

## Requirements before public release

1. Identify and preserve copyright/licensing notices of all statically
   linked Nintendont, WiiMC, MPlayer, FFmpeg, libogc and other dependencies.
2. Obtain permission/relicensing from the copyright holders of incompatible
   GPLv2-only code, or replace incompatible code with a legitimately
   compatible implementation. Mere renaming, private branches, or converting
   sources to static archives does not resolve the license incompatibility.
3. Review source-offer and attribution obligations for the actual final DOL.
4. Pass functional playback and return-to-loader tests independently.
5. Update the release gate only after documenting the resolved legal basis.

This document flags a genuine blocker; it does **not** grant permission,
claim a license resolution, or constitute legal advice.

Source references:
- https://github.com/FIX94/Nintendont/blob/master/loader/source/menu.c
- https://github.com/FIX94/Nintendont/blob/master/loader/source/main.c
- https://github.com/SuperrSonic/WiiMC-SSLC
