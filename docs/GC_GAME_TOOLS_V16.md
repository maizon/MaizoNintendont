# MAIZO GameCube profile backup and launch counter v1.6

- Native per-game GameCube launch count is incremented only in the per-game launch configuration path, immediately before the selected game starts. No extra hooks in a running GameCube game.
- Launch count stored under profiles/stats_<GameID>.dat, checksum-validated and saturates at 4294967295. This is a launch count, not gameplay time.
- Press L in the existing game settings screen to back up the original 8-setting legacy GameCube profile and new VI geometry profile; press R to restore. Confirmation required.
- Backup files use backups/<GameID>_prefs.bak and backups/<GameID>_video.bak. Both files are validated for expected length, magic and safe option bounds; the geometry backup also verifies its checksum.
- Missing files are skipped. A missing or corrupt backup does not overwrite a valid active profile.
- Only preferences, not ROMs, save files, memory card files or controller.ini, are included.
- Read-only or full USB/SD volumes cause silent launch count failure (game still launches); backup UI reports no files copied.
- No changes to original Nintendont kernel, WiiMC or WiiSX code. CI is not a substitute for hardware tests.
