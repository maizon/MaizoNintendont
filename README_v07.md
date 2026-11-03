# MaizoNintendont 0.7 — Maizo Home (Wii)

This repository builds from pinned FIX94/Nintendont upstream and applies
**loader-only** UI patches. It does not redistribute Nintendo game images.

## Exactly what the 0.7 integration currently implements

- Graphite gray / slate UI, compact Home 3-card horizontal carousel with
  selected game title and Game ID, and Library 3-/4-column grid.
- Persisted Home/Library view, grid columns and visual controller prompt
  profile (GC, PlayStation, Xbox, Switch, Generic).
- Button badges (visual profiles do **not** modify HID .ini mappings).
- A boots the selected title immediately; X opens an independent per-game
  panel: Play, Cheats, Game settings, Saves, Favorite. Y toggles views.
- Functional settings categories and eight library sidebar actions.
- Old CRT-mode UI removed. Classic video offset handling remains upstream.
- Functional Gecko/Ocarina text-code browser for each Game ID: downloads
  a `/txtcodes/GAMEID.txt` from RC24 mirror (with archive fallback), parses
  recognized 8-hex + 8-hex lines, shows individual cheats, toggles them and
  writes `/codes/GAMEID.gct` immediately. Supported title/revision availability
  depends on the source. Download may fail with HTTPS/Cloudflare or when the
  cheat provider is offline. It is not validated on every game.
- Selective primary cover vs full-cover GameTDB downloads. B cancels a batch
  **between** files; current synchronous HTTP requests cannot be interrupted
  mid-file. Files already completed are preserved.
- Bundles four real Lucide SVG icons (house, grid, heart, settings); build
  rasterizes them to Wii-compatible PNG at 48px, and they are actually drawn
  in the launcher. Attribution and license in `assets/icons/LICENSE-LUCIDE.txt`.
- Build artifact follows `apps/Maizo/boot.dol`, `meta.xml`, `icon.png`
  so it can be installed via the Homebrew Channel.

## Critical features still NOT implemented or NOT validated

- **In-game SELECT -> sd:/apps/Maizo/boot.dol**: not implemented. GameCube
  exit uses the existing resetstub/return path, which does not accept an
  arbitrary .dol file destination. Modifying that path without testing risks
  console crashes. Do not claim this package fixes Wii-Menu returns.
- Online cheat network availability, revision-specific verification,
  complex conditional/placeholder codes, recovery of partially downloaded
  TXT files and speed on physical Wii have **not** been verified. Cheat file
  generation supports standard Gecko hex-word syntax only.
- Background resumable/cancellable HTTP transfers, online gameplay banners/
  screenshots/logos, dynamic text scrolling, cheat code compatibility validation,
  automatic HID config creation, perfect video calibration: pending.
- This build is compiled in CI only; **must be tested on a real Wii**.

This is the working v0.7 foundation toward the complete 220-item scope,
not a claim that 220 features are already finished.

## Controls

- A (confirm): launch selected GameCube game immediately.
- X (options): show per-game menu.
- Y: toggle Home <-> Library.
- B: original Nintendont Settings view; sidebar has Settings as well.
- Home Up: enter library sidebar; grid Left from first column: sidebar.
- Controls menu: choose PlayStation/Xbox/GameCube/Switch/Generic **visual**
  profile separately from keymapper and `/controllers/VID_PID.ini`.
- START retains upstream storage/device behavior.

## Upstream source and credits

- Original GameCube loader kernel: FIX94/Nintendont, commit
  `c683db301c941a64e6fe5cef6ac079bd1a726074`.
- Icon subset: Lucide Icons, ISC License and Feather-derived MIT notices.
  Source SVG paths `assets/icons/`; please retain LICENSE-LUCIDE.txt.
- Main cover artwork endpoint: GameTDB. Online full-cover endpoint availability
  and license depend on GameTDB content.
- No guarantees on every HID controller, GameCube title, revision, or Wii.
