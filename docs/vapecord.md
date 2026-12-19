# VapeCord compatibility

**Tested configuration** — Azahar 2127.1, European Welcome amiibo 1.5, offline, with the pinned VapeCord checkout. [Move Furniture trials](#optional-move-furniture-on-azahar) cover both emulated console models. The [Disable Item Locks tests](ground-restore.md#starting-with-disable-item-locks-enabled) cover both startup states on Azahar. Physical hardware and other optional cheats remain unverified.

The [separate hardware trial](hardware.md) adds a provisional EUR original map. The runtime checks the two uncertain boundary groups before assigning sites. A title ID alone never authorises outdoor patches. The host audit checks all outdoor hooks against both editions of the Move Furniture address table.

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

The 72 outdoor hooks share no patch addresses with these eight sites. Run `python tools/check.py --vapecord refs/Vapecord-ACNL-Plugin` to compare both EUR columns and check callback assignments, activation and rollback. Add `--game path/to/update.app` for an instruction check against the supported EUR WA update. The five placement and handling calls must share one destination because the pinned callback caches the first target.

## Optional Move Furniture on Azahar

The combined build runs the outdoor placement hooks automatically. Move Furniture is an optional VapeCord feature for indoor rooms. To use outdoor furniture, open pockets, choose a piece and select **Display**. Leave the optional setting off if you do not need its indoor behavior.

These checks used muted, isolated Azahar 2127.1 copies of the EUR Welcome amiibo 1.5 town. The Hardware32 trial used the explicit 32 limit. A diagnostic driver selected the real menu entry by its persistent ID and called its enable and disable methods. The normal VapeCord callbacks installed and removed the hooks. The driver sampled all eight instruction words against their values before the first toggle. No extra hooks or menu automation ship in the normal build.

| Test | Result |
|---|---|
| R334, six house visits per profile | Alternated on and off at each town entry. All eight sites changed while enabled, stayed changed in the house and returned to their original words after disabling. Both profiles completed three on/off cycles. |
| R334, streaming and lamp | On each of the twelve rounds, all actors unloaded at the house and all 32 returned at the cluster. Each item matched its reservation. The lamp switched on or off on each visit. |
| R336, handling | With the option on, pushed and pulled a cushion on New and a two-cell dresser on Old. Turned once with the option off and reversed with it on. Y returned the exact item to pocket index 12. |
| R336, pockets | Opened pockets and selected Display for that same item. At update 138 the slot was empty, the dresser held the item and the count was back to 32. The actor reached ready state on update 185. Both stayed present through disabling at 451. |
| R336, cushion | Walking into the displayed cushion reached seated action 124. Walking away ran 125 and 126 and returned to standing action 6. |
| R337, on and off on each profile | At the 32-piece cap, Put on Ground removed 2E43 from pockets and left it at (41,30) without changing the outdoor count. In room 3, Display removed 2F28 from pockets and increased the native count from nine to ten with one matching actor. |

R333 produced no walking samples and was excluded. R335 selected a different pocket item, so only R336 counts for the round trip. Test substitutions were in memory. After shutdown both copies matched the original pockets, dresser contents and both layout files. The building and player checksums passed. No change to the gameplay hooks was needed. These runs did not exercise every indoor building or another plugin writing over the same sites.

## Compatibility test sequence

1. Back up the save. On Azahar, use an offline test town and record the emulator build, title ID, revision and active plugin. Cold boot between configurations.
2. Establish baselines with the game alone, then VapeCord alone. Verify indoor chair use and ordinary outdoor item dropping.
3. Test the mod alone, then together with VapeCord's menu available and optional cheats off. Place a chair, sit, stand, enter and exit a building, pick up the chair and check inventory counts. Repeat with a switchable lamp.
4. Toggle Move Furniture before and after placement. Verify both features still work or the conflicting action is explicitly disabled. Check indoor placement and normal controls again.
5. Repeat on supported hardware after Azahar passes. Record frame time and memory with and without VapeCord at the same furniture density. Keep unverified revisions marked unsupported.

