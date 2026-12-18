# Dense panel layouts

This Azahar experiment targets European Welcome amiibo 1.5. The normal plugin and Hardware32 still use one model pool. See [wall mounting](wall.md) for placement and [heavy combinations](heavy.md) for the primary pool.

Build with `./build.ps1 -PoolTrial -WallTrial` to produce `local/WallPoolTrial.3gx`. Omit `-WallTrial` for floor tests in `local/PoolTrial.3gx`. Use only a disposable emulator profile. The default active limits remain 12 and 16. Write the two ASCII digits `32` to the test profile's `sdmc/Vapecord/OutdoorLimit.txt` to repeat the pressure test.

## What ran out

Sixteen simple panels (2FE3) with one light apiece need 32 actors. R1243 ran out of contiguous model space at 88,776 bytes with repeated lights and 80,584 with mixed lights. The next request needs 96,000 bytes. The stage still had an opening of 548,000 bytes. All failed Display attempts left the pocket item intact.

The experimental allocator waits until the [expanded primary pool](heavy.md) has moved into structure memory and all previous model requests have settled. When the largest primary opening falls below 144 KiB it can create one 396 KiB child in the stage, requiring an opening of at least 532 KiB and checking that 128 KiB remains afterwards. The original model, stage and graphics checks still apply. There is no model simplification or sharing of animation state.

The game chooses the next model bank independently of the outdoor actor index. R1246 showed the occupied mask advancing from 0x7E to zero to 0xFC0 across a distance trip. The trial checks the EUR table signature, owning heaps, slot count and allocation bitmap before changing **free** bank allocator pointers. Occupied banks keep the heap that owns their memory. Before native teardown one bank owns each heap and all other aliases are cleared. The routing scan is bounded by 33 banks and runs on admission.

## Emulator results

Each row covers both emulated console types. The muted diagnostic plugin included the VapeCord build, extra logging and scripted input. It injected each item into pocket index 12 of a disposable copy then used X, touch and Display every 260 updates. The mixed set used 2A0A, 2FCB, 2AFC, 2AA4, 2A81, 2AAF, 2AD9, 2B9F, 2D77, 2D0A, 2DD9, 2CD5, 2D7B, 2E2E, 2EB9 and 2FCA.

| Run | Layout | Ready after placement | First distance return | Second return |
|---|---|---|---|---|
| R1243 | Repeated 2A0A | 24 | 24 | 24 |
| R1243 | Mixed lights | 25 | 25 | 25 |
| R1244 | 32 cushions, four controls | 32 | 31–32 | 32 |
| R1247 prototype and R1248 integrated | Both panel layouts | 32 | 32 | 32 |

R1248 also restored 16 panels and 16 lit attachments on each of 12 house exits. Ready requires native state 2 and at least 30 transform samples. Counts fell to zero on both trips away. The smallest reported stage opening after a house visit at the final checkpoint was 151,712 bytes. Memory readings are admission samples. Accelerated concurrent runs cannot establish physical frame rate. R1244 V had one missing cushion at the first return checkpoint. See the deferral test below.

Run `python tools/compare_panel_density.py` with the eight private trace directories in A B C D U V Y Z order. The control reports the first return separately so a temporary shortfall stays visible.

## Saves and distance deferrals

R1250 used four disposable save copies. Each began with an empty outdoor layout and injected the test stock into one pocket. After the distance trips and three house visits it saved with 32 active pieces. R1251 launched fresh emulator processes with no injections and repeated both trips, three more house visits per profile and a second save. All eight saves had matching player and building checksums, items, map coordinates, turns, power fields, support links and dresser slots. The second save left the already committed layout generation unchanged. The default power value of zero still produced 16 lit actors. Add `--cold SAVES P0 P1 P2 P3` to the comparison command with snapshots under `SAVES/<profile>/<run>` and the four corresponding trace directories.

R1254 instrumented restore deferrals over 80 more cushion returns. Eleven returns triggered the NPC guard. It checks the footprint against villager positions and also defers if the NPC manager is unavailable. At the last sample 75 had all 32 ready, one had admitted the last cushion while its model was still initializing, and four still had 31 admitted. All five delays recorded the NPC guard and none recorded memory pressure. R1244 V also reached 32 admissions six updates before departure, too late for the readiness check. That run lacked the NPC probe, so its original cause is unconfirmed. Keep deferring occupied tiles to avoid trapping villagers.

## Repeated pickup

R1252 attempted to pick up the panel with a full pocket after taking its light. The second pickup left the panel in place and opened the native full-pocket path. The script missed the next inventory opening. R1256 isolated one Y pickup followed by Display per light, with no injected items. The initial routing policy failed on replacement four with repeated lights (68,768 bytes contiguous) and replacement three with mixed lights (89,248 bytes). The light stayed in the pocket in all four tests.

R1258 switched earlier to protect the last primary opening. This improved the repeated set to 14 replacements and the mixed set to 13. Moving models between heaps still left holes. The next trial compares five bytes of allocation bits before redirecting a free bank. When a previously occupied bank becomes free it can prefer its former heap, where the same model should fit again. Every request still needs a contiguous opening of 96,000 bytes.

R1260 preferred the released bank's heap. All 64 replacements succeeded and both heaps returned to their starting contiguous openings in each profile. R1262 approached the same layout in reverse order, which changed the initial allocation order during streaming. Both repeated-light profiles passed reverse and shuffled replacement and saved. In both mixed profiles the secondary opening was 93,344 bytes. Subsequent allocations used the primary until it reached 92,872 bytes. The fifth replacement failed with the correct item still in the pocket and the test skipped saving.

R1264 adds 12 KiB to the secondary pool while keeping the 128 KiB stage reserve and 8 KiB preflight allowance. Older traces through R1262 used 384 KiB. The stress sequence takes each lamp in reverse order, then in steps of seven from index five modulo sixteen, then in placement order. Each trial presses Y at update 90, opens pockets at 235, touches slot 12 at 285 and selects Display at 340. The pocket and model checks run at 210 and 499. The test uses no inventory injections after the original R1250 setup.

All 192 R1264 replacements passed. Each pickup left 16 panels and 15 lit attachments. Each Display emptied the test pocket and restored the sixteenth light. The mixed layout had a smallest observed secondary opening of 105,632 bytes at the replacement checkpoints. All four profiles saved. Each advanced exactly one generation relative to the last committed layout. The read-only audit matched every item, position, support, turn, power field and dresser reservation against the original layout.

R1265 restarted those saves in fresh processes. All 12 subsequent house exits restored 32 ready actors with all lights on. The last admission at each checkpoint reported 139,424 bytes contiguous on the stage. This is a narrow margin over 128 KiB. Check effects, navigation, other towns, fallback and physical hardware before considering promotion.

## Graphics pressure

R1268–69 started with a desktop TV and green lamp. They added 20, 24, 28 or 30 fans and filled remaining cells with cushions. The two 168 KiB graphics heaps ran out before models in all eight profiles. The 20-fan layouts accepted 26 pieces. The other layouts stopped after the 21st fan with 23 pieces. The refused Display actions retained the pocket item.

R1272–73 tested 256 KiB per physical graphics area in the isolated emulator. The combined 524,288 bytes remain below the 624,000-byte reservation of the old 24-bank trial. Every actor keeps its own graphics data. The per-request checks still require 22,420 contiguous bytes on both sides. See [graphics ownership](graphics.md).

The 20-, 24- and 28-fan layouts reached 32 after placement. One 20-fan house checkpoint showed 31, then the next returned to 32. The layout requesting 30 fans stopped at 31 pieces including the TV, lamp and 29 running fans. The last request reported just 76,488 contiguous model bytes, below the required 96,000. Larger graphics heaps cannot fix that model limit. The hardware profiles remain unchanged.

The guarded implementation in R1276 checks both parent heaps independently at setup. A cap above 24, a matching heap signature and at least 644 KiB contiguous admit a 256 KiB graphics child. Otherwise that channel keeps 168 KiB. Host tests check the exact threshold and one byte below it. Admission still validates the actual child size.

Both emulated console modes selected the larger heaps. The 20- and 24-fan layouts restored 32 ready actors at all 24 checkpoints across initial placement, two distance returns and three house exits per profile. The smallest aligned parent opening sampled after setup was 448,639 bytes. These observations only cover this town. They do not measure free device VRAM.

R1277 forced only the graphics sizing input to zero. Both channels selected 168 KiB in all four profiles. All four accepted 26 pieces including 20 fans and kept each refused cushion in pockets. Distance and house return counts ranged from 23 to 26, so an accepted layout can still exceed the restore capacity after streaming. Repeat with real low-memory towns before hardware use. Run `python tools/compare_dense_graphics.py A B C D` with the four private trace directories to check the initial count, exact pocket outcomes, fan power, unloads and fallback sizes and report every return count.

## Combined profile

R1288 repeated the reverse-order replacement test on the saved layouts after integrating the graphics checks and selector changes. All four muted profiles used a 100% emulator speed limit. At the 500-update checkpoints all 64 lamps were back on their own panels. Each process then made eight house visits. All 32 exits restored 16 panels and 16 lit attachments. Both graphics areas selected 256 KiB. The stage opening at the last admission on return was 139,424 bytes. This run left the saves untouched. Concurrent emulation cannot establish a device frame rate.
