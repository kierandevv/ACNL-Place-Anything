# VapeCord compatibility

**Tested configuration** — Azahar 2127.1, European Welcome amiibo 1.5, offline, with the menu from the pinned VapeCord checkout and optional cheats off. Inventory Display, interaction, pickup and house entry worked in the copied town. Physical hardware, the optional Move Furniture feature and third-party extensions remain unverified.

The [separate hardware trial](hardware.md) adds a provisional EUR original map. The runtime checks the two uncertain boundary groups before assigning sites. A title ID alone never authorises outdoor patches. The host audit checks 44 outdoor hooks against both editions of the Move Furniture address table.

## Identify the executable first

The [VapeCord title table](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/include/core/infrastructure/Address.hpp#L6-L29) distinguishes the original release from the separately sold Welcome amiibo edition.

| Region | Original title ID | Welcome amiibo title ID |
|---|---|---|
| Europe | `0004000000086400` | `0004000000198F00` |
| North America | `0004000000086300` | `0004000000198E00` |
| Japan | `0004000000086200` | `0004000000198D00` |
| Korea | `0004000000086500` | `0004000000199000` |

An original cartridge can run updated code. Record both the title ID and version on the title screen, then fingerprint the active executable including any installed update. Never select hooks by region or packaging alone.

[VapeCord's version check](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/src/main.cpp#L26-L78) expects 1.5 for both European titles and 1.0 for the North American Welcome amiibo title. The latter is an upstream exception. It does not establish support for an unupdated original game. Decline the override on version mismatch. Pre-update New Leaf is outside the current scope.

## Choose one loader path

[Azahar's plugin loader](https://github.com/azahar-emu/azahar/blob/master/src/core/hle/service/plgldr/plgldr.cpp#L100-L133) scans `sdmc/luma/plugins/<16-digit uppercase title ID>/` and returns after the first successful .3gx load. It can fall back to `sdmc/luma/plugins/default.3gx`. Two side-by-side plugins cannot supply both features this way.

For simultaneous use, keep stock VapeCord as the only plugin and use a separate game code patch, or build one combined plugin. The combined route requires [VapeCord's custom CTRPF build](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/tree/31257966100051f3ae134f6dea3786f400d310d2#build-on-windows). Review its [PolyForm Noncommercial license](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/LICENSE.md) before distributing modified sources or binaries.

## Avoid overlapping patches

[Move Furniture](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/src/features/MiscCodes.cpp#L118-L210) hooks five calls and returns the player's indoor status. This provides leads for tracing indoor behavior. It does not demonstrate an outdoor furniture manager, collision, seating or saving. The following virtual addresses come from [upstream's address table](https://github.com/RedShyGuy/Vapecord-ACNL-Plugin/blob/31257966100051f3ae134f6dea3786f400d310d2/include/core/infrastructure/Addresses.hpp) and are **conflict candidates only**.

| Call | EUR | EUR Welcome amiibo |
|---|---|---|
| Move | 0x4E0768 | 0x4E0768 |
| Pick up | 0x677AF8 | 0x677AF8 |
| Place 1 | 0x76A888 | 0x76A860 |
| Place 2 | 0x26FED4 | 0x26FED4 |
| Place 3 | 0x4E68F0 | 0x4E68F0 |
| Light switch visibility | 0x326D20 | 0x326D20 |
| Light switch function | 0x326B3C | 0x326B3C |
| Move button | 0x325EEC | 0x325EEC |

The source audit found no exact address shared by the 44 outdoor hooks and the eight EUR WA sites above. Run `python tools/check.py --vapecord refs/Vapecord-ACNL-Plugin` to repeat it. It checks the hook list against both instruction profiles and reads the fourth column of the pinned address table. Two hooks at different sites can still affect the same action. Keep Move Furniture off during placement tests.

Avoid sharing these sites. Verify original instructions before installing each hook, and restore only instructions the mod still owns. Check for conflicts after startup too, since the user can toggle Move Furniture later. Include the light switch and move button patches in that audit. Never globally force the indoor flag.

## Compatibility test sequence

1. Back up the save. On Azahar, use an offline test town and record the emulator build, title ID, revision and active plugin. Cold boot between configurations.
2. Establish baselines with the game alone, then VapeCord alone. Verify indoor chair use and ordinary outdoor item dropping.
3. Test the mod alone, then together with VapeCord's menu available and optional cheats off. Place a chair, sit, stand, enter and exit a building, pick up the chair and check inventory counts. Repeat with a switchable lamp.
4. Once hook ownership checks exist, toggle Move Furniture before and after placement. Verify both features still work or the conflicting action is explicitly disabled. Check indoor placement and normal controls again.
5. Repeat on supported hardware after Azahar passes. Record frame time and memory with and without VapeCord at the same furniture density. Keep unverified revisions marked unsupported.

