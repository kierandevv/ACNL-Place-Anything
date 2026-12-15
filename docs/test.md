# First Azahar test

Use EUR Welcome amiibo **0004000000198F00** with the 1.5 update. Back up the full town before starting. Use a disposable copy when possible. The plugin switch itself only backs up the existing .3gx file. VapeCord may update its own settings and backups.

1. Close Azahar. From this project in PowerShell 7, check the installed update and VapeCord files. The commands assume the standard Windows user directory and a single profile.
   ~~~powershell
   $sd = "$env:APPDATA/Azahar/sdmc"
   $update = Get-Item "$sd/Nintendo 3DS/*/*/title/0004000e/00198f00/content/00000000.app"
   python tools/verify.py $update.FullName
   ./azahar.ps1 Check
   ~~~
2. Stop on any mismatch. With a working VapeCord setup, run **./azahar.ps1 Enable**. This backs up Vapecord_Public.3gx beside the plugin under a non-plugin extension and activates the combined build. A second .3gx in the folder will block switching.
3. Cold boot with the 3GX loader enabled. Decline version overrides. Keep cheats including Move Furniture off. Confirm that a normal indoor chair works. Open the main VapeCord menu and select **Place Anything - lab**. Photograph the stage, manager, slots and block size.
4. Go outdoors in the main village. Stand still in a clear, flat grassy area away from water, cliffs, paths, doors, events, NPCs and buildings. Leave the tile immediately east and its surroundings clear. The prototype only checks for an empty, unlocked item cell. It cannot detect every obstruction.
5. Open the same entry. Record the values. Cancel for a read-only check. To test spawning, accept once and immediately close the menu. The request expires in 15 seconds. Reopen the entry after a few seconds and record its status. Restart the game for another attempt.
6. If a chair appears, check for a solid footprint, sit from the front, stand, walk away and come back. Check shadows and clipping. Only after those checks, enter a building and return. The test does not recreate the chair after unloading. Avoid pickup, moving, multiplayer and saving. Quit without saving.
7. Close Azahar and run **./azahar.ps1 Restore** to bring back the previous plugin. Restore before activating a newer build.

## What to report

Send both menu photos, the Azahar build, what happened after confirming, whether sitting and standing worked and what happened at the doorway. If it crashed, record the last action, exception PC and LR, and the relevant end of the Azahar log. Omit personal paths and save data.

| Status | Meaning |
|---|---|
| Unsupported code or unavailable pool | An instruction, data check or read failed. Do not force it. |
| Ready without a prompt | One of the emulator, town, manager, room, network, save or capacity checks failed. |
| Waiting for manager | The update hook has yet to handle the request. |
| Cancelled | The scene, target or timing check failed. |
| Factory returned null | The native factory declined the request. |
| Actor requested | A pointer was returned. Loading, rendering and interaction still need observation. |

