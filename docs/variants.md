# Dialogue and model checks

All measurements below use isolated EUR Welcome amiibo 1.5 towns in Azahar. Display the item from pocket 12, face its front, tap A for five polls, finish the service, then pick it up with Y. Each scene starts from the same save copy. No disposal or transfer in this audit was saved.

## Storage

R379 included every item in classes 23 through 26 in Item.bin. That gives 49, 20, 33 and 5 items respectively. The seven earlier examples covered each player pose but missed three shorter door lengths among the five models in class 26.

| Item | Indoor first menu | Indoor idle after closing at 90 | Earlier town first menu |
|---|---:|---:|---:|
| 2DF4 | 16 | 97 | 30 |
| 2E15 | 20 | 101 | 30 |
| 2E97 and 2ED0 | 23 | 104 | 30 |
| 2C6E | 30 | 111 | 30 |

The generic hand pose now follows the model. On the first open state the service records the elapsed age plus one for the handoff. It uses that same duration when closing and retains the old upper bound if the model is late. R384 omitted the handoff update and released the player early. Class 25 needs one more poll before requesting storage to preserve the long cues on 2E41 and 2E92. The player clip itself stays at 11 updates.

[Storage results](storage-variants.csv) combine R385 with R389 for 29E0, 29E1, 2C6E, 2DF4, 2E15, 2E41, 2E90, 2E92, 2E97 and 2ED0. R389 covers every class 26 model after the map change. All 107 matched player clips, drawer states, menus and cue IDs over 123 paired updates each. All returned to pockets. Both first handles had identical gain whenever both were live.

The strict gain comparison still flags 2E90. Its opening handle cleared on update 21 indoors and 22 outdoors. After both stopped, the cached values differed for 68 samples. The gain column includes silent samples. Keep the discrepancy visible. Do not prolong or stop playback to match a stale value.

Use `python tools/compare_drawers.py --variants house.bin town.bin` for 520-row trials with the [drawer diagnostic layout](timing.md#matching-the-drawer-and-its-sound). Start the front tap at tick 272 and attempt pickup at 418. The reader rejects a partial set or mismatched IDs, as well as failed pocket transfers. A cached gain mismatch still returns a nonzero exit status.

## Native dialogue

R381 compared the full dismissal sequence. R386 repeated it after giving the Wii U and both fortune scripts their last update before releasing the standing pose. All eight handhelds returned to idle at 165, the Wii U at 166, both Bellpoints at 167, bamboo grass at 156 and the Lovely Phone at 423. These are input-dependent observations. The game runs the dialogue. The plugin does not time out the reader.

R383 advanced the Gossip Stone with A. One room offered a secret while the other played the bouncing response. Both branches appeared outside across R381, R383 and R386. Different tip text or a different response can change the time to idle and the cue. The outdoor wish and phone dialogue also accepted A and returned to pockets.

The manual has different prompts. The indoor read choice requested system title 00040030/00009802, which the test NAND lacks. Azahar stopped progressing on this path. The town description and the cancellation path work. Reader entry and return remain unverified. No replacement applet or game assets are distributed.


## Disposal

In R380 the two powered models accepted another request during compaction. Indoors, repeated taps played the reach and left the machine running. The town now checks phase 2 at release and again before service entry. After confirmation the service advances the first native animation step. The trash bin 2BF8 and busing station 2F76 finished on updates 277 and 276 in both scenes. The other six models could reopen and cancel normally.

In the first trials the village map delayed the picker until update 20. R382 started closing it on tap release, reaching 17. R387–388 advanced the map and list exit animations together, leaving menu creation and teardown to the game. This brought the picker to 13 outdoors versus 10 indoors. The lid state still starts at 8 versus 7. The first lid cue matched at 9. The [later reach trials](#bin-reach-and-map-timing) replace these timings. The picker still waits for release.

R388 selected a pine chair and exotic bureau in slots 14 and 15, checked mask C000 and confirmed on each of eight models. Both disappeared at update 168. R390 filled every free pocket after Display, including slot 12, and repeated confirmation. Every case went from zero to two free slots, then to one when Y returned the bin to slot 14. Slot 12 kept its replacement item. These are disposable fixtures. Restricted items, other residents and saved disposal outcomes require separate checks.

[Dialogue and disposal traces](dialogue.csv) show the last return to idle, menu transitions in decimal, cached cues in hex and differing player clip samples. Count the first sampled A poll as 1. R386 tapped B for five polls every 24 updates beginning at 81. R388 selected the two pockets by touch, confirmed, retried A during the lid animation and dismissed any reopened picker with B. All 23 cases recovered their displayed item. This measures interaction paths, not every possible line of text or game reward.

All four profiles were shut down and checked against their backups. Pockets, dresser inventories and outdoor layout files were unchanged. No pending writes remained.

### Bin reach and map timing

R868 measured menu 2A on update 10 indoors and 13 outdoors after a five-update tap. Increasing the number of map animation steps after requesting the picker made no difference. The map had already finished its animation. The game still needed time to unload it. R869–871 varied the map exit, the standing pose and the native request independently. R872 exposed a second problem. Preparing the map early left it hidden after a sustained grab. R873 restored it on a grab but the shortest taps still opened one update late.

The map now starts closing when a bin reach starts. The map controller takes up to five paired steps while closing. The game still unbinds it. On a grab or cancellation, the mod withdraws an unprocessed close or requests a normal reopen. A successful picker owns the map until it closes. This means the lower map can briefly disappear during a long grab. The change adds no actor allocations or save fields.

A tap ends the reach on release after at least two updates. On the first idle handoff the service checks the actor and resident, snapshots pockets and starts the lid. Two updates later it requests the cue. On the next update it rechecks the actor, resident, loan and menu before asking for the native picker. A failed request closes the lid. The [confirmation checks](engine.md#native-disposal-and-fortune-dialogue-r140-r141) still apply.

### Replay the disposal checks

Use four muted EUR Welcome amiibo 1.5 copies. B and A are indoors, D and C outdoors. B emulates Old 3DS. Display from pocket 12, then stand 31 units south facing north. Each trial starts at zero. No save is requested.

- R879 and R880 use four consecutive 800-update trials per profile. B and D use 2BF5, 2BF7, 2F76 and 2FB9. A and C use 2BF6, 2BF8, 2F98 and 30B0. Set pockets 14 and 15 to 2BC7 and 29E0 at 260. R879 fills all empty slots with 2C46 first. Tap A at 280. In R879 also tap the greyed-out ladybug at (285,82) at 326. In both runs tap (235,187) at 347, (285,187) at 380 and (260,220) at 416. Use five updates per tap. Retry A at 520, cancel at 608 and pick up at 700.
- R881 uses 2BF5 and 2BF8 respectively. In 2,720 updates start at 280 and repeat every 192. Hold A for 1, 2, 3, 4, 5, 6, 8, 9, 12, 16, 17 and 18 updates. Cancel at offset 95. Pick up at 2600.

Run `python tools/compare_bins.py A B C D` with the private Vapecord folders. Each row has 16 little-endian 32-bit words. Record item, update, pocket 12, menu, pockets 14 and 15, a rolling checksum of the other 13 items and appearances, input, lid state, first live cue, selection mask, result, player clip, map flags, player action and the audio word at object offset 0x80. Compare clip and action duration separately because the outdoor motion hook uses action 196. Inspect the mask while the picker owns the selection. Its old value can clear one update later outdoors before the picker opens.

### Results and grab release

R879–880 matched player clips, lid state, picker visibility, cue starts and pocket transfers across all 16 paired trials. The greyed-out slot never entered the final selection. The game confirmed mask C000 at 431 and removed only slots 14 and 15 at 442. With full pockets the bin returned to 14, preserving the replacement in 12. With space it returned to 12. The two compactors ignored a retry while running. The other six bins reopened and cancelled.

R881 matched all 24 paired inputs. For tap length H up to 17 the reach lasts max(2,H) updates. For a five-update tap with the first A sample counted as 1, standing and the lid start at 7, the sound starts at 9 and menu 2A appears at 10. A hold of 18 opens no picker. The town map returned after the grab.

The strict comparison reports seven samples with different live cue handles. In R880 the first busing station sound cleared one update sooner outside. In R881 the first sound cleared one or two updates later outside on five taps. R879 had no such differences. Use `--timing-only` to report these separately while still requiring matching cue starts, IDs, interactions and transfers. These muted runs cannot establish audible equivalence. Do not force an early stop to make a handle disappear.

R878 exposed an extra outdoor hold update on release after pushing, pulling or turning either bin. The final hold countdown now ends on release for sustained grabs across furniture families. R882 repeated both bins, R883 used 2C46 and 29E0, R884 used 2BC7 and 2F28. All 24 movements matched player clips, return to idle and furniture yaw. Check the final depth of each slide, the map after each move and pickup. R882 also reopened the picker after the fourth move.

For these 1,300-row runs use the same order of profiles. Replace words 4–6 with actor X, actor Z and player Z as float bits and word 8 with actor yaw. Start four movements at 260, 420, 580 and 740. Hold A at offsets 12–85 inclusive and apply the stick at 37–45 in order up, down, left and right. Stand at the front of the current piece before each attempt. For bins tap A at 910. Press B at 1010 and Y at 1150.

### Changed pockets after confirmation

R885 used the same item order and input schedule as R879 outdoors on all four profiles, leaving pocket 12 empty. After the native result changed to 1 with mask C000 at 431, the driver edited one selected slot at 435. B and A substituted 2C46 in pocket 14. D and C changed only the appearance of pocket 15 to 1, restoring the appearance at 507. In these traces word 6 records that appearance byte. In all 16 trials the stale selection removed neither item. Y returned the bin to pocket 12. No pocket replacement was written back by the plugin. The checker requires both selected items to remain intact through the end of the trial.

### Saving and reloading bins

R886–889 used two new isolated copies of the [31-piece stereo fixtures](selector.md#shuffle-pickup-and-a-second-player) after R696. S used New 3DS emulation with 2BF5 at (40,27). T used Old 3DS emulation with 2BF8 at (43,27). Both ran EUR Welcome amiibo 1.5 and an instrumented Hardware32 plugin. The game performed all six Save and quit operations. Start a fresh emulator process for every run.

| Trial | S | T | Saved layout |
|---|---|---|---|
| R886 | Confirm pockets 14 and 15 | Cancel both selections | Generation 18, 32 pieces |
| R887 | Select pocket 13 and cancel | Confirm pockets 14 and 15 | Generation 18, 32 pieces |
| R888 | Pick up the bin | Pick up the bin | Generation 19, 31 pieces |
| R889 | Reload and observe | Reload and observe | No further save |

Start from generation 17 with 2C46, 2E71, 2C4B and 3039 in zero-based pockets 12–15. Only in R886, substitute the test bin for 2C46 in memory at 330. Open pockets at 360, touch pocket 12 at 410 and choose Display at 465. At 483 the bin took the last active slot and reserved dresser index 159. In R886 and R887 press A at 740. Touch the first target at 820 and the second if applicable at 860. Touch Confirm or press B at 905. Confirmation produced mask C000 at 920 and removed both items at 931. Cancel closed at 926 without removing anything. In R888 press Y at 740. The bin returned to pocket 12 at 741. In each of these three trials press Start at 1560 and A at 1668 and 1768.

Both towns loaded all 32 actors by sample 34 on each restart before pickup. The bin stayed reserved while displayed. Saving the second interaction left both layout slots and the pending file unchanged, even though the native save changed. An inventory-only save can change the resident checksums while the existing pending copy stays at the already published generation. Check its stamp against the save that published that layout. After pickup the layout payload matched the initial 31 records byte for byte. All four dresser inventories matched the original. The only pocket changes were the substituted bin and the two confirmed removals. The other resident slots were checked for collateral changes. Only player one interacted.

Run `python tools/compare_bin_saves.py snapshots S-traces T-traces`. Under both `snapshots/S` and `snapshots/T`, keep `before`, `886`, `887`, `888` and `889` directories containing the closed save's garden_plus.dat, both layout slots and the pending file. Keep all captures private. The checker verifies the eight player checksums, building checksum, reservations, fallback slot, pending copy and complete pocket and dresser bytes at each stage.

Trace folders contain Pa886.bin through Pa889.bin. Capture 1,800 rows per save and 2,300 on the final reload. Each row stores 16 little-endian 32-bit words in order. Record the bin ID, update, pocket 12, native menu, pockets 14 and 15, active actor mask, injected buttons, record count for this bin at its tile, shelf index or 999, reserved item or zero, pocket 13, selection mask, result, player action and the driver's save eligibility flag. The checker derives the expected inventory independently of that flag.
