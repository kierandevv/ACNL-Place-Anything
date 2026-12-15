# Pocket placement test on Azahar

## Test the player workflow

Use European Welcome amiibo **0004000000198F00** with update 1.5, the 3GX loader enabled and a backed-up test town. Cold boot after installation. Decline version overrides. Keep multiplayer and optional cheats off, including Move Furniture.

1. Look for **Pocket Display enabled**. The plugin starts automatically. You should never need to open the VapeCord menu to place anything.
2. Start with the desktop TV to repeat the crash case. On another boot try the paper tiger. On a separate boot put an ordinary, unwrapped, single-tile chair in your pockets. For example, take a pine chair from storage. Confirm ordinary indoor actions are unchanged.
3. Stand still in the main village facing a clear, flat grassy tile away from water, cliffs, paths, events, villagers and buildings. The prototype checks only item occupancy and locks. It cannot detect every obstruction.
4. Open pockets and select the chair. Photograph the choices. **Display** requests the actual furniture model. **Put on Ground** is the normal leaf drop. The labels may vary by language. Cancel and check that a tool has its usual actions.
5. Select the chair again and choose **Display**. Close pockets. Record the notification, whether a model appears in front of you, and whether the item remains in pockets. The current preview intentionally keeps the item. A nonzero factory result does not prove successful loading.
6. If visible, check collision, sit, stand, then walk away and return. Check clipping. After those checks, enter a building and return. The prototype does not reload the chair. Avoid moving or picking it up. **Quit without saving.** Restart to try another actor request.
7. Report the menu photo, outcome and the last lines of the log at **%APPDATA%/Azahar/sdmc/Vapecord/PlaceAnything.log**. For crashes record the last action and exception PC and LR. Omit personal paths and save data.

## Install or revert

With Azahar closed, run in PowerShell 7 from the project root. These commands assume a standard Windows profile and a working matching VapeCord install. Back up the entire town separately. The switch script backs up only the plugin.

~~~powershell
$sd = "$env:APPDATA/Azahar/sdmc"
$update = Get-Item "$sd/Nintendo 3DS/*/*/title/0004000e/00198f00/content/00000000.app"
python tools/verify.py $update.FullName
./azahar.ps1 Check
~~~

Stop on any mismatch. For the first install run **./azahar.ps1 Enable**. If an older development build is active, run **./azahar.ps1 Restore** before enabling the new build. Restore also returns to the previous custom plugin after testing.

## Diagnostics

| Observation | Interpretation |
|---|---|
| No log | Check plugin loading, version and SD file access. |
| Unsupported game or emulator / Hook conflict | The inventory feature did not activate. |
| Only a normal drop option | Verify the item is unwrapped and a single-cell floor piece. Check the log for a wall or large item exclusion. |
| Display available | The menu predicate ran. Confirm both choices appeared. |
| Clear the tile ahead | Check the adjacent cell, locks and map bounds. |
| Furniture pool unavailable | The manager pointer was null. Check the setup mask below. |
| Pool read failed / Pool allocation failed | A game memory read failed or the pool buffer was null. |
| Town setup incomplete / Unexpected pool size | The full startup sequence or two-block layout was not observed. |
| Game declined actor | The factory returned zero. |
| Actor requested | The factory returned a pointer. Check appearance and interactions separately. |

## Reading the village setup log

Cold boot from the game list. Do not reload an emulator state. First verify the village loads. If startup fails, restore the prior plugin and capture the last Azahar log lines around ModuleFtr. The setup mask in PlaceAnything.log is hexadecimal. Add the flags observed during startup.

| Flag | Meaning |
|---|---|
| 01 | Requested Ftr from the stage module loader |
| 02 | Submitted the expanded village process list |
| 04 | Reached the two-slot allocation request |
| 08 | Reached the furniture manager field scan and skipped it |
| 10 | Unexpected process or command layout |
| 20 | Skipped non-offline stage |
| 40 | Module request or linked TV reference missing during village build |

The expected first placement attempt has setup 0F, two slots, a 2944-byte block and nonzero manager and buffer addresses. Read the action result line. Display available alone does not sample the pool. An actor request still requires visual confirmation.

## Module link diagnostics

After a cold boot select the desktop TV in pockets and choose Display on clear terrain. If the game reports **Furniture module not linked**, stop the test and keep the log. That message means the guard prevented a factory call. A successful link still needs a visibility and interaction check.

Stay offline from startup until exit. The route field reports 0 if the Ftr request was unseen, 1 for stock heap settings and 3 for the revised split. Route 2 belongs to the previous stage-buffer build. DLL and net show the largest aligned blocks in hexadecimal bytes when sampled. Check for route 3, setup 0F and a resolved TV address. DLL can be below 48000 after the file has been allocated. If the town fails to load, close Azahar and use ./azahar.ps1 Restore before resuming ordinary play. TV and fn show the import and first initialization method. A table value of 007B1C68 or 007B1C70 indicates an unresolved import. Check the emulator log for ModuleFtr loading during the village transition, after the last unload. A load earlier in player selection does not count.

## Invisible model test

Use the desktop TV on flat grass. Close pockets, stay nearby for at least ten seconds and move around the target. Note whether the model is visible immediately or appears later, whether it lines up with the shadow and whether collision matches its location. Quit without saving. If still invisible, repeat with the paper tiger on a fresh boot.

The plugin writes three Render samples after 15, 60 and 150 menu callbacks. Coordinates, heights and scales are in hundredths of a game unit. Values reflect the input before correction. Matrix, draw and scale counters stop at 180. The draw counter records entry before visibility checks. A zero scale **count** means the monitored ground scale call was not observed. It does not mean a zero scale **value**. Lifts and resets count corrections. If scales and matrices update normally, investigate scene traversal and materials next.
