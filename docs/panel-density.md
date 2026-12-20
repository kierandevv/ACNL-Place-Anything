# Dense panel layouts

This Azahar experiment targets European Welcome amiibo 1.5. The normal plugin and default Hardware32 configuration use one model pool. Hardware32 now supports [opt-in extra model memory](hardware.md#optional-extra-model-memory) with a [bounded graphics adjustment](#balancing-stage-and-graphics-memory). See [wall mounting](wall.md) for placement and [heavy combinations](heavy.md) for the primary pool.

Build with `./build.ps1 -PoolTrial -WallTrial` to produce `local/WallPoolTrial.3gx`. Omit `-WallTrial` for floor tests in `local/PoolTrial.3gx`. Use only a disposable emulator profile. The default active limits remain 12 and 16. Write the two ASCII digits `32` to the test profile's `sdmc/Vapecord/OutdoorLimit.txt` to repeat the pressure test.

## Balancing stage and graphics memory

At cap 32 with a 744 KiB primary heap and 376 to under 512 KiB of stage space, the [smaller secondary pools](streaming.md#smaller-secondary-pool) now cover two additional cases. The panel trials below used the larger budgets.

Hardware32 requires the extra pool flag, an active cap above 24 and a verified model bank method. With the 744 KiB primary pool and a stage opening below 552 KiB, use a 376 KiB second pool if at least 512 KiB is free. Delay switching until the largest primary opening drops below 136 KiB. This leaves more room for replacements in the second pool. Keep the existing 396 KiB allocation and 144 KiB switch threshold for larger stage openings or smaller primary pools, subject to the existing 532 KiB minimum. Keep the chosen size for the life of that heap. No allocation may leave less than 128 KiB contiguous at the stage check.

With the same opt-in, check each graphics parent independently at setup. Allow 192 KiB where 580 KiB is available, leaving 384 KiB plus a 4 KiB allowance. Otherwise keep 168 KiB. The two graphics parents are separate from the stage. The dedicated Azahar pool trial still uses a 256 KiB ceiling. Actor models, texture detail and animation channels are unchanged.

### Replacement trials

Use the four custom-building A profiles from [the developed tests](developed.md#extra-model-pool-with-custom-buildings) with the wall and extra model flags enabled. Restore the 16 panels and lights. Follow the 500-update [replacement sequence](#repeated-pickup) using only pocket 12. R1974 and R1975 used reverse order. R1976 and R1979 also used the shuffled and forward orders, resetting the player to the starting tile just before Y and X and recording X/Z.

- R1974 used a 144 KiB switch threshold with 388 KiB in New mode and 396 KiB in Old mode. The mixed New profile reached a 97,440-byte secondary opening, just 1,440 bytes above the native request. In Old mixed trial 14 the wrong lamp entered pockets, 2A0A instead of 2AFC. Display reported an occupied panel. The original trace lacks player coordinates, so the cause is unresolved. The last three attempts on that profile are excluded from successful replacements.
- R1975 used 376 KiB and the later switch. All 64 replacements succeeded. The smallest model opening at the checkpoints was 105,632 bytes and the stage opening reached 162,976 bytes.
- R1976 tested the longer sequence with 168 KiB per graphics area. Both repeated-light runs passed all 48 replacements. Both mixed-light runs failed on replacement 21. Graphics area A had 18,560 contiguous bytes against the required 22,420. The 2FCB lamp stayed in pockets. Later gestures in those two runs no longer tested the intended items.
- R1977–78 and R1980–81 verified clean saves and cold restores on layouts B and C at the original and 176 KiB sizes. Clean loads alone missed the problem.
- R1979 added 8 KiB per graphics area. Repeated lights passed, but both mixed cases stopped at replacement 24. Area A had only 10,240 contiguous bytes. The 2AD9 lamp stayed in the pocket.
- R1982 used profile 2's mixed layout in all four profiles. The same 48 replacements passed at 192, 208, 224 and 240 KiB per area. At 192 KiB the minimum reported aligned opening at admission was 26,624 bytes against the 22,420-byte guard. This was the smallest passing candidate tested. A 192 KiB pair costs 48 KiB more graphics memory than the original pair. The compact model pool separately returns 20 KiB to the stage. The two budgets are not interchangeable.
- R1983 fixed both graphics areas at the selected 192 KiB budget on the four A profiles. Each emulated device type ran repeated and mixed lights. All 192 replacements returned the expected lamp to its panel with 32 ready actors and 16 lit attachments. The smallest sampled stage opening was 162,976 bytes. Save and Quit at update 24,260 advanced each layout one generation. The saved pieces, links, pockets, dresser and building records matched their starting values.

Run `python tools/compare_pool_balance.py local` against private traces. R1983 has 24,500 rows of 16 little-endian words. Each row records the target ID (save request after the last trial), update, pocket 12, used and ready actor counts, panels, lit lamps, model opening at admission, graphics A opening, stage opening, graphics B opening, result, graphics sizes in KiB (A times 1,000 plus B), primary and secondary openings and player coordinates (X high, Z low). Compare the pickup at offset 210 and replacement at 499 in each 500-update trial. R1974 through R1976 used stage space, secondary selection and actor cap in place of the two graphics readings and sizes. The first two runs also lacked the coordinate word.

### Intermittent incomplete opening

R1984 loaded the four R1983 saves and two independent layouts B and C with 318 replacement building files per profile. Five of six initial loads reached 32. In New mode on mixed profile 2, only 15 panels and 15 lamps were present from update 64 through 339. The free model opening at 320 was 154,784 bytes. The trace cannot identify which restore check held back the pair. R1986 repeated the same save in isolation and loaded all 32. The retry trace includes the first run followed by the repeat. The checker reports the original miss separately.

All 18 R1984 house exits restored 32 actors. The minimum sampled stage opening rose from 139,424 to 159,904 bytes in A and B. R1985 loaded all six new saves in fresh processes and restored the full layout after each of 12 distance trips. Inventory, building records, layout generation and links matched throughout. The retry also passed three exits and a save. Instrument per-piece restore decisions before attributing the miss to memory, collision or scheduling. Leave the option off by default.

### Per-piece cold starts after the selector audio changes

R6101 and R6102 use the four R1983 saved layouts on the EUR Welcome amiibo Hardware32 path with the optional pool, cap 32 and new wall placement off. Profiles 0 and 2 use New 3DS emulation and 1 and 3 use Old. Profiles 0 and 1 repeat one lamp model. Profiles 2 and 3 have 16 different lamps. All use the 318 replacement building files. The emulator start time setting was 1797724800 with offsets of 4, 7, 10 and 13 hours in R6101, then 15, 17, 19 and 21 in R6102. These are configuration values. The trace does not record the town clock.

Run `python tools/check_panel_opening.py local 6101 6102` against the private captures. After town setup and 320 eligible input samples, set the test player at (1328, 976). At 400 move away to (2096, 2144). Repeat every 600 updates for six approaches per boot. The first approach follows a fresh process. The other five are distance returns. No forced villager positions or game saves. Preserve the pre-test profile before swapping in a fixture and restore it after shutdown.

Each row contains 48 little-endian words. Words 0–5 give sample, pool method, cap, occupied mask, player X and Z. Words 6–8 give the last admission's model and stage readings and model pool size. They are not continuous free-memory measurements. Words 9–15 give the cumulative restore decision count, saved record count, ready actor count, panel count, lit attachment count, ready mask by layout index and last NPC point in eighths (X high). Only interpret the point on a visitor decision. Words 16–47 report each record's decision since the previous sample, packed as four bytes in order of reason, tile X, tile Z and one-based parent. Zero means no decision. The counter guards against overwritten decisions.

The diagnostic build tags each return from `restoreOne`. Codes 1–3 mean invalid shape, parent index or attached model. Codes 4–7 cover player and support waits. Codes 8–10 cover fit, probe success and upper reservation. Codes 12–15 cover ground level, map probe failure, probe success and floor reservation. Code 16 is spawn refusal and 17 is successful publication. Codes 20–22 distinguish NPC contact, a snowball and unavailable actor data. Bit 7 of the reason marks probes. The runner, coordinates and probes stay out of production.

All eight fresh boots and 40 distance returns reached 32 ready actors at sample 63. All 1,536 decisions were successful publications. All lamps remained lit from full readiness until departure. Every cycle had unloaded by sample 540. The four layouts retained their inventory, generation, 32 records, 16 support links and building data. This does not recover the missing R1984 cause or demonstrate that every placement clears on hardware. Keep the earlier miss visible.

### Temporary panel obstruction

R1987 and R1988 used the four saved A layouts from R1983 with the same cap, optional pool and custom buildings. For eight cycles of 500 updates, go to (1328, 976) at 0 and (2096, 2144) at 380. Keep the real villager check. In the diagnostic plugin also return Waiting at that check for the floor piece at (40, 25) until update 180 of each cycle. Apply this extra condition to profiles 0 and 1 in R1987 and 2 and 3 in R1988. This swaps the repeated and mixed layouts between the blocked and free groups. No actual villager was moved.

All 32 control approaches reached 32 ready actors by update 63. All 32 blocked approaches held 15 pairs while blocked and reached 16 pairs at 213 without a house visit. Each blocked cycle logged ten waits on the target cell. No pressure or dormant decisions occurred. All actors unloaded on departure, and inventory, layout and links matched after the unsaved trips. This reproduces a possible explanation for the missing pair. R1984 lacked the decision counters needed to confirm it. Keep checking for natural obstructions and avoid placing a panel through a villager.

Use `python tools/compare_restore_wait.py local` on the private captures. Each of 4,000 rows holds 16 little-endian words. Record pool method, sample, cap, layout size, ready actors, panels, lit lamps, cumulative villager waits, player edge waits, dormant decisions, memory or cap pressure, last villager cell (X high, Z low), player X and Z, occupied slot mask and missing parent slot waits. Readiness requires 30 matrix samples and actor phase 2. The checks cover actor state and saved ownership. They cannot establish the exact first visible frame.

### Villager scans during restoration

Only the floor piece reserves walking space. Restoring a lamp to a panel or an item to a tabletop now uses the same collision rule as Display. Check that the support exists and is ready, accepts the item and has room. Keep player clearance and all floor obstruction tests. Skip the second villager list scan and map lookup for the attachment.

R1989 measured the previous behavior on the four R1983 saves and R1990 repeats the route with floor-only scans. Use 16 cycles per profile of 600 updates each. Approach at (1328, 976) at 0 and leave for (2096, 2144) at 400. Use the emulator time offsets 4, 7, 10 and 13 hours respectively. Leave villager movement under game control. Each profile includes the 318 building files and uses the optional extra pool.

Run `python tools/compare_restore_scans.py local` with the private traces. Use the R1987 row format with zero-based word 2 replaced by the cumulative villager scan count and word 15 by the last blocking position in eighths of a world unit (X high, Z low). Check the blocker against the 15.5-unit clearance, allowing for quantization. Compare ready counts, lit lamps and active masks every update on clear approaches, excluding the first return from the incomplete layout.

- R1989 made 2,048 scans in 64 approaches. All reached 32 at update 63. R1990 made 1,061 scans including 38 waits. Clear approaches used 16 scans instead of 32. This halves the scan count for these pairs, with no measured change to frame time implied. The 60 directly comparable cycles matched every update. Pockets, dresser, pieces and links matched on all eight unsaved runs.
- R1990 profile 1, Old mode, recorded three natural obstructions. Cycle 3 waited once at (40,27) and reached 32 at update 78. In cycle 4 a villager occupied the exact centre of (44,31) at all 25 checks from 25 through 393. Only 15 panel and lamp pairs appeared before departure. All 16 returned at 61 in cycle 5. Cycle 6 waited 12 times at (44,29) and reached 32 at 243 without leaving.
- This reproduces the 30-piece symptom with a confirmed occupied tile. R1984 has no position evidence for the villager. Keep investigating any missing pair on a verified clear tile. Never force a floor piece through an occupant.

### Saving with an occupied panel tile

Use the R1983 saves, repeated and mixed lamps, both emulated console types and the optional pool. Remove a different lamp with Y at update 350 from the [R1917 approach](wall.md#recovering-saved-wall-items). Move away at 500. Return at 700 with the player centred on (44,31). This deliberately prevents one panel and its lamp from spawning. There are now 29 ready actors, 31 saved pieces and 15 attachment links. A pickup makes the layout dirty so a stale layout cannot pass.

R1991 pressed START at 960 and A at 1068. This missed the second confirmation and serves as an unsaved control. R1993 added A at 1168. All four native saves advanced the layout generation by one. Only the selected lamp moved from its original dresser slot to pocket 12. The unspawned panel and lamp kept their slots, state and link. All four fresh starts and distance returns showed 16 ready panels and 15 lit lamps. All four residents' pockets and dresser contents matched the expected snapshot. These tests used player obstruction and Save and Quit. The next test covers Save and Continue with a villager.

Use `python tools/compare_deferred_save.py local` with private traces. R1992 is the restart driver for the R1993 snapshots. Move away at 500 and return to the pickup site at 800. For the two save attempts record 1,200 updates and for the restart record 1,400. Use the R1987 format with zero-based word 2 for pocket 12, word 11 for buttons and word 15 for the player action. Compare native counters against the same seed, expecting one advance for startup alone, two after Save and Quit and three after restart.

### Save and Continue with a villager on the panel tile

R1994 and R1996 repeated the pickup and distance unload from R1993. Return to the pickup site at 700. From 660 to 1899 place a live NPC previously observed in the walking callback at the centre of (44,31). Use START at 960 and A at 1068, then Down at 1130 and A at 1168. Move the NPC clear to (1504,1008) at 1900. This controlled positioning is confined to private diagnostic builds. It does not measure spontaneous villager movement.

R1994 set the position only during ordinary input samples. These stopped during the save transition. Three profiles already had the pair back at the first sample after saving, so the run only establishes obstruction before saving and ownership after saving. Do not infer continuous occupancy from the input samples.

R1996 also set a listed walker on the tile immediately before each clearance check for that panel during the transition. Each profile logged 20 such checks. All four returned to player control at sample 1203 with the layout advanced one generation. The 29 ready actors included 15 panels and 14 lit lamps until the villager moved. The missing pair returned at 1935 in all four runs without another room transition.

The deferred save checker also reads these 2,300-row traces. Replace word 0 with layout generation, 8 with the positioned NPC coordinates, 9 with the last blocked tile and 10 with the last blocker position in eighths. R1996 uses words 12 and 13 for transition checks and successful walker placements. The input driver records the positioned walker separately from the first NPC touching the footprint. In profile 1 these coordinates sometimes differed. Check the latter against the 15.5-unit margin around the tile. R1995 and R1997 restarted the respective saves with the R1992 route. All eight restarts and distance returns restored 16 panels and 15 lit lamps. The removed lamp remained in pocket 12. All other records, attachment links and inventories matched the expected pickup snapshot.

## Hardware32 with regular graphics sizes

R1964–67 used the Hardware32 configuration, a cap of 32 and the regular 168 KiB graphics areas. Four isolated European Welcome amiibo 1.5 Azahar profiles loaded the same town with the R1917 starting layouts. Profiles 0 and 2 used New 3DS mode and 1 and 3 used Old 3DS mode. Two used repeated lights and two used mixed lights. New wall placement stayed disabled. The diagnostic plugin sampled the restored actors and drove the player. It supplied no items or layout changes.

| Checkpoint | Single pool | Extra pool enabled |
|---|---:|---:|
| Initial load, four profiles | 24 each | 32 each |
| First and second distance returns, eight checks | 24 each | 32 each |
| Three house exits per profile | Not measured here | 32 on all 12 |
| Save and Quit followed by a cold start | Not measured here | 32 on all four |

Without the flag, each 744 KiB primary pool had only 72,504–89,420 contiguous bytes left at the final checkpoint. Another request needed 96,000. With the flag, total model capacity reached 1,167,360 bytes. All 16 lights were on. The smallest sampled free stage block with both pools present was 189,860 bytes. Four Save and Quit cycles and four fresh launches preserved every pocket, dresser, generation, placement and support link. These are capacity and ownership measurements. They do not establish physical frame pacing, console headroom or the same result in another town.

The runtime verifies the model table entry and nine instructions that read the bank bitmap. European Welcome amiibo must match 0082D144. For European original the table can also point 40 bytes later if the entire sequence matches. That second address is a candidate covered by synthetic tests only. An unrecognized method leaves the base display profile active without the second heap. Before allocation the plugin checks all 36 bank owners and the occupancy count, then checks again before redirecting free banks. These runs used the original 168 KiB per area. The later replacement trial above identified a graphics shortfall.

R1968 forced the method check at 0082D154 to fail in the diagnostic plugin. All four profiles reported method zero and matched the 24-piece baseline. R1969 supplied the flag with a cap of 16. All four stayed at 16 and allocated no extra pool. The installer and rollback tests covered both European packages on disposable SD directories.

Run `python tools/compare_extra_pool.py local` on the private traces and save copies. Start beside the panels at (1328,976), move to (2096,2144) at 330 and 910 and return at 580 and 1160. For R1966 instead visit the house at 340, 660 and 980, returning to the panels each time. Use START at 1350 and confirm at 1458. R1967 boots the R1966 saves. R1964–65 used the same diagnostic binary with the flag absent then present.

Each row has 16 little-endian words. Record verified method, sample, cap, record count, ready actors, panels, lit mounts, last admission model and stage openings, total model capacity, extra heap pointer, current stage opening, player X and Z, live slot mask and secondary selection. R1966 substitutes completed house visits and held buttons for X and Z. Traces contain 1,600 rows or 1,580 for Save and Quit.

See [custom building comparisons](developed.md#extra-model-pool-with-custom-buildings) for the same test with LayeredFS enabled.

## What ran out

Sixteen simple panels (2FE3) with one light apiece need 32 actors. R1243 ran out of contiguous model space at 88,776 bytes with repeated lights and 80,584 with mixed lights. The next request needs 96,000 bytes. The stage still had an opening of 548,000 bytes. All failed Display attempts left the pocket item intact.

The experimental allocator waits until the [expanded primary pool](heavy.md) has moved into structure memory and all previous model requests have settled. When the largest primary opening falls below 144 KiB it can create one 396 KiB child in the stage, requiring an opening of at least 532 KiB and checking that 128 KiB remains afterwards. The original model, stage and graphics checks still apply. There is no model simplification or sharing of animation state.

The game chooses the next model bank independently of the outdoor actor index. R1246 showed the occupied mask advancing from 0x7E to zero to 0xFC0 across a distance trip. The trial checks the EUR table signature, owning heaps, slot count and allocation bitmap before changing **free** bank allocator pointers. Occupied banks keep the heap that owns their memory. Before native teardown one bank owns each heap and all other aliases are cleared. The routing scan runs on admission and covers the configured bank count, currently 36 in Hardware32 including the four slots reserved for public seats.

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

## Walking through the panel rows

R1665 loaded an empty layout because the diagnostic build bypassed saved placements. Exclude it. R1666–R1672 used the experimental wall and pool options on four disposable EUR Welcome amiibo 1.5 profiles. Profiles 0 and 1 had identical lamps. Profiles 2 and 3 had mixed lamps. Each started with 16 simple panels and 16 mounted lights. Keep the main build limits unchanged.

Use the inner panel at column 40 on profiles 0 and 2, or 43 on 1 and 3, row 29. Alternate walking from row 30 to 28 and back. Each trial takes 400 samples. Allow up to 480 extra polls before sample 110 to select a recent walking villager. Set the starting position once and observe through sample 349. Count arrival within four world units of the destination. Keep the first arrival separate from subsequent native movement.

Press Y at sample 25 of trial 4 to take the light and trial 6 to take the panel. R1667 used trials 8 and 16 instead. The second pickup needs an extra pocket, so clear slot 13 in disposable memory only. Check the original lamp in slot 12, panel 2FE3 in slot 13 and the exact actor counts. A ready actor needs state 2 and at least 30 matrix samples. Every remaining attachment must be lit. No trial saved these edits.

| Run | Goal supplied to the walker | 16 lit panels | Target panel bare | Target removed |
|---|---|---:|---:|---:|
| R1666 | Redirect existing walks | 6/16 | 4/8 | 8/8 |
| R1667 | Longer repeat | 5/32 | 8/32 | 32/32 |
| R1668 | Maintain a native walk request until arrival | 16/16 | 8/8 | 8/8 |
| R1669 | Issue one native request | 0/16 | 1/8 | 8/8 |

These fractions measure arrival within the observation window. In R1668 every obstructed walk used the adjacent aisle, deviating about 32 units and arriving in 107–157 updates. Taking the light left the detour intact. Taking its support opened a direct path with at most 0.55 units of lateral movement and arrival in 51–76 updates. The mod never repeats a villager's request in normal play. The maintained request isolates steering from the lifetime of a native action.

### When the destination changes

R1670 repeated the single request while recording the unmodified goal at entry to the walking hook. In 15 of 24 obstructed trials it matched the test destination at least once. Those walks received only 48–89 matching updates and none arrived during those updates. The other nine never presented that goal. All eight direct walks after pickup reached it. The steering code never signalled a stop on an update with the requested destination.

R1671 compared 128-unit straight walks along the aisle at X 1328 or 1360, from Z 1008 to 880 and back. Four maintained requests stopped short of Z 880 at X 1360. R1672 read native ground item 0074 there, compared with empty 7FFE at X 1328. Shift the test one cell south to Z 1040 and 912. All 16 maintained requests then reached their goals. In **both** straight tests only 11 of 16 single requests reached the hook with the specified destination. None reached it while that goal was active. Each received at most 89 matching updates, with no stop from the mod. This also occurs without a detour. The tests do not identify a universal timeout or demonstrate that every spontaneous walk finishes. Keep scripted destinations and real hardware open.

Run `python tools/compare_panel_routes.py P0 P1 P2 P3` on private trace directories. Each row contains 16 little-endian words. Record trial index, continuous sample, pocket 12, input, ready count, panel count, lit count, walk updates, walker, X and Z float bits, navigation revision, pockets 13–15 and player action. R1670–72 replace the final three fields with counts of matching goals, other goals and route stops. R1672 replaces pocket 12 with the ground item at row 27.

### Ordinary schedules and conversations beside panels

R1911–13 used the four isolated EUR Welcome amiibo 1.5 profiles with the experimental wall and pool options, stock buildings and a 32-actor limit. Run `python tools/compare_floor_index.py --social P0 P1 P2 P3` with the private trace folders in order. No changes to the normal build or actor budget were needed.

**Unprompted walks.** R1911 offset the clocks by 2, 5, 8 and 11 hours. Each profile recorded 6,000 input polls on January 18, 2027. Place the player once beside the rows and leave the villagers alone. Word 0 records the date in the [ordinary walking format](navigation.md#floor-index-and-ordinary-walking). From poll 240 all 16 panels and 16 lit attachments were ready in every profile. Only profile 2 had nearby traffic, for 3,929 polls. Across 6,252 walk updates there were 330 redirects and 15 redirected stops. Every such stop had a goal on an occupied panel. In each case the same actor later moved more than half a tile within 19–1,088 input polls. This interval includes time without any walking request. One actor accounted for all 15 stops. No villager centre entered a panel cell during the measured dense interval.

**Conversation and departure.** R1912 suppressed restoration in the driver. R1913 loaded the layouts. Face north from Z 976 in profiles 0/1 or south from Z 912 in 2/3. Use X 1328 for even profiles and 1360 for odd profiles. Between polls 676 and 700 place the most recent walking villager at the same X and Z 944 after checking NPC list membership. Send A at 700–703. Send B for four polls every 30 polls between 800 and 1899, starting at 810. Leave all villagers' positions and goals alone after 700.

All eight runs changed from idle to standing action 15 at 701 and returned to idle at 884–1004. All eight speakers subsequently moved more than a tile. Speakers and dialogue could vary between boots. No text comparison was made. The 16-word rows hold input, sample, nearby and overlap counts, ready, panel and lit counts, walk updates, actor, player X/Z, actor X/Z, redirects, player clip and action.

| After return to idle | Speaker walk updates | Updates inside panel cells | Redirects | Redirected stops |
|---|---:|---:|---:|---:|
| R1912 empty control | 2,762 | 485 | 0 | 0 |
| R1913 loaded | 1,665 | 0 | 682 | 16 |

Every control crossed at least one future panel cell. All 16 loaded stops targeted occupied cells. No speaker was forced to keep a goal. A repeated request can still end at the same occupied tile. These observations cover ordinary walking after a conversation. Event scripts that bypass the walking callback still require separate checks.

All twelve boots passed player, building and town checksum checks with unchanged pocket and dresser contents. Six conversation boots generated a Redd or Katrina event entry at the plaza. The private saves were restored after testing. Physical memory and timing remain open.
