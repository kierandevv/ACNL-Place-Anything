# ACNL Place Anything

The goal is to place ordinary furniture in town and use it as you would in a house. The first experiment asks the game's own furniture factory to create a lab chair. It does not replace a public works model.

**Development build, untested in game.** Only European Welcome amiibo 1.5 on Azahar has a spawn experiment. It may crash, return nothing, or create a chair without working interactions. It has no pickup, persistence or inventory integration. Use an offline disposable town. Do not save during the experiment or install on hardware yet.

[Progress and test matrix](docs/plan.md) · [Azahar test](docs/test.md) · [Engine findings](docs/engine.md) · [VapeCord compatibility](docs/vapecord.md) · [Placement tests](core/README.md)

## Build on Windows

Use PowerShell 7, Python 3, Git for Windows and devkitPro under C:\devkitPro with devkitARM, libctru, 3gxtool and [VapeCord's CTRPF fork](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin#build-on-windows). Use a dedicated checkout under refs. The script regenerates its Makefile, src/main.cpp, localization and overlay files. It temporarily maps the project to Q to handle spaces in its path. Pass -Drive R if Q is occupied.

~~~powershell
git clone https://github.com/RedShyGuy/Vapecord-ACNL-Plugin.git refs/Vapecord-ACNL-Plugin
git -C refs/Vapecord-ACNL-Plugin checkout 31257966100051f3ae134f6dea3786f400d310d2
./build.ps1
~~~

The local output is **local/PlaceAnything.3gx**. Building leaves Azahar untouched. The plugin includes the pinned VapeCord menu. Other custom add-ons such as PWP Swapper are absent. The [upstream license](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/LICENSE.md) applies to VapeCord. Keep game code, save files, reference checkouts and builds out of commits.
