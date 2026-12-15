# ACNL Place Anything

## Player workflow

**Open pockets outdoors → select your furniture → choose Display.** This is the game's localized indoor placement command. The mod should enable it automatically, with no need to open VapeCord, enter an item ID, use a hotkey or select a spawn position. Face the space where the furniture should go. **Put on Ground** should still drop the item normally.

The intended finished behavior is the same as indoors. Successful placement moves the selected piece out of pockets, retains its customization and supports interaction, movement, pickup and persistence. A failed placement must leave the item in pockets. Normal indoor and non-furniture actions must remain intact.

## Development status

The EUR Welcome amiibo 1.5 Azahar prototype adds Display for eligible single-cell floor furniture. It asks the native actor factory to preview one piece per boot. **The prototype deliberately keeps the item in pockets.** There is no persistence or pickup yet. The first pocket test confirmed the menu and action dispatch. Placement stopped at an unavailable furniture pool. The next build reached the actor factory but crashed on a desktop TV after the furniture module unloaded. The link guard blocked the same failure with the stage buffer experiment. The current Azahar experiment uses the normal module heap with 64 KiB reassigned from the network heap at startup. **Stay offline for the entire session.** The desktop TV now has a reported shadow and collision, but its model was invisible in the first successful spawn test. The latest build checks the model transform and scale. Visibility and interaction remain unverified. Back up your town, stay offline and quit without saving.

VapeCord currently loads the hooks automatically and provides diagnostics. It is a build dependency, not a placement interface. The previous lab menu has been removed.

[Progress and test matrix](docs/plan.md) · [Azahar test](docs/test.md) · [Engine findings](docs/engine.md) · [VapeCord compatibility](docs/vapecord.md) · [Placement tests](core/README.md)

## Build on Windows

Use PowerShell 7, Python 3, Git for Windows and devkitPro under C:\devkitPro with devkitARM, libctru, 3gxtool and [VapeCord's CTRPF fork](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin#build-on-windows). Use a dedicated checkout under refs. The script regenerates its Makefile, src/main.cpp, src/platform/ctrpf/Plugin_Patches.cpp, localization and overlay files. It temporarily maps the project to Q to handle spaces in its path. Pass -Drive R if Q is occupied.

~~~powershell
git clone https://github.com/RedShyGuy/Vapecord-ACNL-Plugin.git refs/Vapecord-ACNL-Plugin
git -C refs/Vapecord-ACNL-Plugin checkout 31257966100051f3ae134f6dea3786f400d310d2
./build.ps1
~~~

The local output is **local/PlaceAnything.3gx**. Building leaves Azahar untouched. The plugin includes the pinned VapeCord menu. Other custom add-ons such as PWP Swapper are absent. The [upstream license](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/LICENSE.md) applies to VapeCord. Keep game code, save files, reference checkouts and builds out of commits.
