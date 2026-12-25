# Kraken 14.00 Payloads

A source for [PS5 Payload Manager](https://github.com/itsPLK/ps5-payload-manager), built from the
[Kraken artifacts folder](https://github.com/MotoSquid/PS5-Kraken-Jailbreak/tree/main/artifacts).
For PS5 firmware **14.00** only.

## Setup

1. Create a **public** GitHub repository and upload everything in this folder, including `.github`.
2. Open **Actions → Update payload list → Run workflow**. This adds AniketosHEN.
3. In Payload Manager, open **Settings → Manage Sources → Add Source** and paste:

   ```
   https://raw.githubusercontent.com/simonk16/kraken-payloads/main/payloads.json
   ```

## Load order after every full restart

1. Your jailbreak
2. kstuff-ng P3
3. AniketosHEN, sent once from the Home screen, then wait a minute
4. ShadowMountPlus

Run `RecompStore installer` once, after those four. Its store is tested on 14.00, but the full installer is not yet.

`RetroArch mount helper` replaces ShadowMountPlus if that will not work. Do not run both.
`Toolbox reset` brings back a missing Toolbox while AniketosHEN is running.

## Updates

The workflow checks upstream once a day. It changes the list only when a file changes, and it stops
without changing anything if a file disappears or fails its published checksum. Payload Manager then
offers the update; nothing is installed on the PS5 by itself. Version labels are set by hand in `update.py`.

## Left out on purpose

- The 14.10 kstuff build: wrong firmware.
- Payload Manager: it hides copies of itself in custom sources.
- `AniketosHEN.elf`: it contains a different build from the tested `bootstrapper.elf`.
- RetroArch, ProsperoStore and emulators: these are folders or app images, not payloads.
- Inkjet, RecompStore and Orbit Store internal helper files: they only work as part of those apps.

## Credits

The payloads belong to their authors: EchoStretch, mja00, drakmor, xS3Cx, Andrew-dll, MotoSquid and
contributors. Source code and licences are linked from the
[Kraken repository](https://github.com/MotoSquid/PS5-Kraken-Jailbreak).
