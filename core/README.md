# Outdoor placement registry

This C++11 header tracks rectangular ground space for one map in RAM. It does
not spawn actors, modify inventory, read the furniture catalog or save a town.
The game adapter must supply verified item data, convert coordinates and
check the placement rules for the current area.

Use one `acnl_outdoor::Registry<N>` per loaded map. For example,
`Registry<128>` occupies at most 1,536 bytes on the tested compilers. This
example measures only the records. Models, animations, sound and actor
instances need a separate measured budget. No heap allocation is required.
Position checks cost at most two scans of N slots plus one callback per
covered cell, only when placing or moving.

- Use zero-based coordinates in consistent grid units. Width and height
  are unrotated positive lengths. Absolute quarter turns 1 and 3 swap them.
  Convert the game's pivot to the minimum corner before calling.
- Supply a read-only `Map::clear` callback that returns true only for known
  usable cells. Avoid reentering the registry. The callback must ignore
  the moving actor. Registered rectangles are checked separately.
- `place` returns a slot index on success. `move` checks the entire new
  rectangle before modifying the slot. Failed operations preserve all records.
  If spawning fails, remove the reserved slot before consuming inventory.
  Clear references when removing a slot because indices are reused.
- The item field is an opaque 32-bit value. Never serialize raw struct bytes.
  The registry lacks layering for objects on tables or walls, furniture state,
  terrain height, interaction zones and pathfinding. It cannot establish
  whether a player can approach or use the object. Run on one thread.

## Tests

From the project root in PowerShell with GCC on PATH, keep assertions enabled.

```powershell
g++ -std=c++11 -Wall -Wextra -Werror -O2 core/test.cpp -o "$env:TEMP/acnl-registry-test.exe"
& "$env:TEMP/acnl-registry-test.exe"
```

The tests cover invalid dimensions, rotation, map edges, overflow, obstacles,
overlap, adjacent rectangles, failed moves, slot exhaustion and reuse.
The same test source also compiled for devkitARM with ARMv6K hard-float flags.
Only the Windows host executable was run.

## Pocket workflow tests

Build core/pocket_test.cpp with the same host compiler flags as core/test.cpp. It checks the two localized action mappings, unchanged Cancel and non-label rows, all 16 placement directions and opposite rotations. These tests do not execute the game hooks.

## Preview tests

With a matching extracted EUR WA 1.5 executable, run the optional geometry check after the ordinary tests.

~~~powershell
python tools/verify.py local/eur.bin
if ($LASTEXITCODE) { throw 'Check the executable revision' }
g++ -std=c++11 -Wall -Wextra -Werror -O2 core/preview_test.cpp -o local/preview_test.exe
if ($LASTEXITCODE) { throw 'Compilation failed' }
./local/preview_test.exe local/eur.bin
~~~

The test reads the native count and signed offsets for each of five shapes and four rotations. It compares each cell and the mean center against the host geometry. Other checks reject a turn onto the player and a blocked second tile, and ensure a failed move keeps the old reservation. The common bed is the only two-cell trial in the plugin.

Build preview_test.cpp alongside the other standalone tests using the same compiler flags. It exercises three reservations and refusal at capacity, tile conflicts, rollback, reset and the 20-step flight adjustment. pocket_test.cpp checks both boundaries of each of the 16 yaw sectors. These tests cannot confirm a game-side animation or actor lifetime.

loan_test.cpp checks exact item words, a changed owner, a changed dresser slot, non-default appearance, identical copies, a filled original pocket, completely full pockets, full storage and repeated pickup. The inventory logic uses fixed-size records and scans the dresser only during placement.

The motion tests cover missing resources, idle fallback and bounded nearest-light selection. Playlist tests cover button and touch mapping, paging, random choice and preservation of memory adjacent to the pad sample. Run the full suite with python tools/check.py.
