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

### Longest storage tap

R1519–1520 tested all 107 IDs at the last eligible tap (17 updates) with a net or shovel equipped in town. Compare body frame, clip, yaw, drawer state, menu, cue starts and hand contact. Require the player to recover exactly one piece, with the tool back in pockets. The room keeps the tool in pockets throughout. All 107 IDs have a passing comparison after the repeats below. Peak hand difference from update four through the last active pose was 0.000275 game units. These trials do not cover every tool on every model, simultaneous users or the full sound mix.

- The R1520 room already had 2DE7 in the house. The sampler continued following the existing actor after pickup. R1521 recorded the instance already present before Display and excluded only that address. Both new copies passed in separate room/town pairs, one with each tool.
- R1520 on 3094 entered action 15 straight from idle and turned to yaw 41147. No reach or drawer animation played. Pickup still succeeded. R1522 repeated all 19 durations with both tools. Both series passed, including the 17-update tap. Retain the interruption in the record.

Run `python tools/compare_storage_catalog.py A B C D U V Y Z` with private trace folders. Split the storage CSV in order into two groups of 54 by appending 29E0 as a control. Alternate columns within each group, R1519 in A/C and B/D, R1520 in U/Y and V/Z. Use the [storage tap layout](timing.md#equipped-storage-and-tap-length), 880 updates per item. Face north from X 240 Z 399 or X 1296 Z 1071. Tap at 455, try B at 527 and every 30 updates through 650, approach at 670, collect at 700 and stow at 815. R1521 uses A/C and B/D with the pre-existing actor in column 13. R1522 uses U/Y and V/Z with the R1518 procedure.

### Storage near a villager

R1523 logged the furniture press handler and nearest villager for 3094 and 2C3E with a net and shovel. All 76 attempts reached the furniture handler, with 68 opens and eight grabs. At the nearest sampled approach (58.5 units) the villager was away from the line of contact.

R1524–1525 used a disposable town and placed a live villager diagonally beside the dresser once, immediately before the first press. The native schedule then continued. Repeat eight five-update taps 300 updates apart. R1524 used offsets (32, −32) with the net and (−32, −32) with the shovel. R1525 swapped the tools and changed the west offset to (−33, −32). In Pa rows record the previous furniture dispatch bits in column 2, nearest villager bearing in 12 and squared distance in 13. Only the isolated test driver moves the villager.

On 46 of 64 presses the native player entered action 15 directly or through 58 before furniture dispatch. The drawer stayed closed. The other 18 reached the furniture handler and opened storage. All eight trials recovered the piece and tool. The net at the west offset reproduced yaw 41126 from R1514. This supports villager priority as an explanation for the earlier interruption. The older run did not log a villager and cannot prove the cause. Do not force furniture through a native conversation.

## Native dialogue

R381 compared the full dismissal sequence. R386 repeated it after giving the Wii U and both fortune scripts their last update before releasing the standing pose. All eight handhelds returned to idle at 165, the Wii U at 166, both Bellpoints at 167, bamboo grass at 156 and the Lovely Phone at 423. These are input-dependent observations. The game runs the dialogue. The plugin does not time out the reader.

R383 advanced the Gossip Stone with A. One room offered a secret while the other played the bouncing response. Both branches appeared outside across R381, R383 and R386. Different tip text or a different response can change the time to idle and the cue. The outdoor wish and phone dialogue also accepted A and returned to pockets.

The manual initially showed different prompts. See the [reader check](#manual-reader-and-fallback). The indoor read choice requested system title 00040030/00009802, which the test NAND lacks. Azahar stopped progressing on this path. The town description and the cancellation path work. Reader entry and return remain unverified. No replacement applet or game assets are distributed.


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

### Bellpoint save cycle

S and T continued from the final bin reload. In R899 the test replaced pocket 12 in memory with 2CA4 on S or 2ECA on T and used Display as in R886. Three successive Save and quit operations per profile used separate emulator processes. Input samples start at zero. The other 31 placements stayed in place.

| Trial | Wallet | Account | Outdoor records |
|---|---:|---:|---:|
| Before Display | 63,658 | 0 | 31 |
| R899 deposit | 63,535 | 123 | 32 |
| R900 withdrawal | 63,658 | 0 | 32 |
| R901 pickup | 63,658 | 0 | 31 |
| R902 final reload | 63,658 | 0 | 31 |

Read each balance through the game on every update. Both models retained the deposit through startup and only returned it to the wallet when the withdrawal completed. Debt stayed at 98,000. The machines used dresser index 159 and the two towns kept their original placement payloads after pickup. This run predates the reach timing change below.

R899 presses A at 740, 850, 940 and 1060. R900 presses A at 740 and 850, Down at 910 and A at 960 and 1080. Type 123 at 1170, 1200 and 1230, then confirm at 1310. Use (102,153), (159,153), (217,153) and (260,219) for five updates each. Wallet and account change together at 1325. Press A at 1420 and 1520. R901 picks up at 740. Save at 1560 except R900 at 2000, then confirm at offsets 108 and 208. R902 has no input after loading.

### Bellpoint dialogue timing

A five-update tap on 2CA4 or 2ECA originally went from reaching to idle for one update before the standing pose. A one-update tap kept the player reaching too long. R906 held A for 1, 2, 3, 5, 8, 9, 12, 16, 17 and 18 updates in turn. Both machines missed every tested release between 9 and 17 outdoors. Indoors the machines accepted them and treated 18 as a sustained grab.

The two machines now use the same release rule as stereos and bins. The opening script needs a separate timing check. R907 moved the player at the right time but started the actor and sound early. R908 matched the opening cue and still accepted B one update early. A sequence pressing B every 30 updates exposed this as a 30-update difference in the closing cue. R912–914 narrowed it to the first input.

R915 sampled the actor's dialogue state. Press A at 740 for five updates. Both machines stood at 746 and started the opening sound at 747. The greeting script selected its message at 750 inside and 749 outside. Either A or B at 818 could then change the closing time. Delaying the entire effect in R916 delayed the sound. R917 tried the first input poll and started the sound too soon.

R918 starts the effect at the next input poll after the first standing update. The existing game-thread reader checks the current resident, player pose, actor and dresser reservation first. There is a fallback on the next service update if input polling is skipped. No buttons are masked. The game owns the message, keypad and balance changes. On all four profiles the selected message changed at 750, the close cue began at 942 and idle resumed at 954. The comparison tracks live audio handle release separately from the cue start.

### Bellpoint comparisons and limits

R919–923 used B indoors and D outdoors for 2CA4, A indoors and C outdoors for 2ECA. Display at 360 as in R899. Each capture has 4,000 rows. Compare from 720, translating the indoor reach, grab and pickup actions to the outdoor action wrapper and checking the actual clip IDs separately.

- R919 repeats the ten R906 holds starting at 740 at intervals of 300. Press B at offsets 85, 115, 145, 175 and 205. All 18 taps reached the machine. Both 18-update holds stayed out of the dialogue.
- R920 repeats ten times with five-update holds on 2CA4 and twelve on 2ECA. Start B at offsets 74–83 and 80–89 respectively, repeating B four more times every 30 updates. The closing cue moved from 122 updates after the first B to 92 at offsets 79 and 86. All 20 pairs matched.
- R921 requests a deposit of 123 with room for 123 or 99, respectively. Both balances reach 999,999,999 at 1325. Only the accepted amount leaves the wallet. Withdrawing 123 at 2725 leaves 999,999,876 in either account.
- R922 starts with 12 coupons. Select Coupon exchange, enter three and confirm. At 1465 the account gains 9,000 Bells, the coupon total falls to nine and the wallet stays unchanged. Withdrawing 123 leaves 8,877 in the account. For R921 and R922 use the R900 withdrawal inputs shifted by 1,400. Pick up at 3800 in R919–922.
- R923 chooses withdrawal with an empty account on 2CA4 and deposit with a full account on 2ECA. Both scenes showed the respective warning, skipped the keypad and preserved all three balances. Pick up at 2170. The two tested furniture menus offered Deposit, Withdrawal, Coupon exchange and Cancel. A payment option was absent even with debt outstanding. This does not establish the options in other loan states.

All ten pairs matched the player actions and clips, actor state, picker, balances and cue starts. The first live cue handle differed on 59 samples at release. These profiles were muted. The comparison cannot establish whether those differences are audible. Only the diagnostic fixture set initial balances and coupon totals. Bellpoint transactions use the native transfer routines.

### Bellpoint persistence after the timing fix

R924–927 started with generation 21 and each machine in pocket 12. S repeated the 123-Bell deposit and withdrawal. T exchanged three of 14 coupons for 9,000 Bells. On restart the account contained 9,000 and 11 coupons remained. Withdrawing the proceeds raised the original wallet from 63,658 to 72,658. The first automated withdrawal on T did not save because the driver incorrectly expected the pre-exchange wallet. R928 restarted from the credited account and repeated the withdrawal with the corrected guard. T's snapshot for the R925 step is from R928. No debug balance changes were used during the saved exchange.

Both machines returned to pocket 12 at 741 in R926. R927 restarted the two towns without any additional transfers. S had 63,658 Bells and 14 coupons. T had 72,658 Bells and 11 coupons. Both accounts were empty. Generation 23 restored the 31 original records and every dresser byte. The checks cover EUR Welcome amiibo 1.5 in muted Azahar, including Old emulation on T. They do not establish hardware timing.

For the exchange press A at 740 and 850, Down at 900 and 940, A at 990, 1110 and 1250, touch (216,153) at 1370, then (260,219) at 1450. Advance at 1560 and 1650. Withdraw using the R900 sequence with (217,95) at 1160 and (159,181) at 1190, 1220 and 1250. Save at 2000 for the exchange and withdrawal. Otherwise use the R899–902 schedule.

### Replay Bellpoint checks

Run `python tools/compare_bank.py A B C D --cold first final S T`. A–D, S and T are the private Vapecord trace directories. The two snapshot roots each have S and T subdirectories with the [same closed files as the bin tests](#saving-and-reloading-bins). Use `before` and 899–902 in the first root, then `before` and 924–927 in the final root. Add `--strict-audio` to reject any live handle difference.

- A–D use 16 little-endian 32-bit words per update. Record item, tick, pocket 12, menu number, wallet, account, first live actor cue, injected buttons, coupons, pockets 14 and 15, debt, player clip, actor state at +834 hex, player action and pocket 13.
- S and T replace the cue with the active mask and words 8–10 with matching record count, shelf or 999 and reserved item. Word 12 is the coupon count in the final cycle and the clip in the first. Word 13 is the menu result. Word 15 is the save request tick. Use 1,800 rows for saves at 1560, 2,240 for saves at 2000 and 3,000 for unsaved runs, including T's first R925 attempt.

### Short taps and holds on dialogue furniture

R929–931 tested the Lovely Phone, bamboo grass, a handheld, the Wii U, the manual and the Gossip Stone on the Bellpoint build. Each was displayed from slot 12. Hold A for 1, 5, 12, 17 and 18 updates, pressing B to dismiss dialogue between attempts. In the house, the first four inputs started an interaction and the last became a grab. In town the one-update tap kept the hand up too long, the five-update tap passed through idle and the 12- and 17-update inputs missed the service. All six could still be picked up.

The menu handoff now covers these furniture classes. A tap lasts through the last input before a sustained grab. The game plays at least two reach updates. On release, recheck the facing tile and actor and use the first idle update for the standing handoff. The phone, bamboo grass and consoles retain their native effect sequence. The manual and stone join the Bellpoint at the input poll for the opening script. Storage retains its door-specific timing.

R932–938 covered all eight handhelds, Wii U, the phone, bamboo grass, the manual, the stone and a Bellpoint control. All 56 taps reached standing on the same update as the room. None of the 14 sustained holds opened a service. All 14 outdoor displays returned to pocket 12. Check the release of B and the actor separately from the handoff.

- The phone, Wii U, eight handhelds and Bellpoint matched player clips, return to idle, actor phases and sound starts throughout. On these 11 models the first live sound handle differed on 18 updates at release.
- In R932 the bamboo wish stayed in phase 4 indoors one extra B interval on the five-update tap. The fifteen-update closing countdown and its final release agreed relative to that transition. The other three taps matched.
- In R934 the Gossip Stone played its bouncing response on different attempts. The matched reach does not establish identical dialogue content. In R939 both scenes chose the same message index and returned to idle at 974 on the same input sequence.
- In R934 the manual closed 46 updates earlier in town on every tap. R939 delayed the first B press until 960. The house asked whether to read and the outdoor version described the item. The message index was 49 hex in the house and 4C hex outdoors. The script entered the message on update 750 in both cases.

### Manual reader and fallback

R940 recorded query 1D followed by 61 on the manual's message interface. Query 61 tests the current room against two room predicates. The console asks 62 instead. R942 changed only the manual's room answer for one actor. All four profiles entered message 49 at 750 and returned to idle at 1086 after cancelling. R939's outdoor description had finished at 974.

On manual use, ask APT about the NAND instruction manual applet (115 hex, flags 11 hex). Require success and a nonzero version. R941 returned D8A083FA with version zero on the test setup. A failed query alone cannot distinguish a missing applet from an unavailable service. In either case keep the original outdoor description. The capability check runs once per interaction. There is no new permanent hook or polling loop.

When available, reuse the console's temporary message table after checking the actor, interface, header, query target and both instructions in its entry stub. Only intercept the selected actor's zero-argument room question after the native method succeeds. Restore the original interface before checking the resident and active loan again. The game still owns the text and choices.

In R946 D, a diagnostic override simulated a positive capability result. The four cancellations matched house B on every measured update. In C the unmodified capability check kept the description and returned to idle at +118 instead of +164. Both paths allowed grabbing and pickup. R947 repeated the handheld 3015 and Wii U after sharing the callback. The handheld differed on three sound release samples. The Wii U matched. **Reader launch, real capability detection on a provisioned system and return from the applet are still untested.**

### Random dialogue and response timing

R943–945 and R948–950 repeated four taps and a sustained grab on the Gossip Stone and bamboo grass in each scene. The first set started dismissal at +80, the second at +240. No random choice was forced.

- Indoor Stone responses included seven bounces and 17 tips. Town had eight bounces and 16 tips. In all 15 bounces the native phase and sound 01000128 started four updates after entering the standing pose. The message appeared 31 updates after the bounce began. All 33 direct tips skipped that sound and phase. Message index 1 identifies the tip branch but does not identify the text within it. Tips can still need different numbers of B presses.
- In 48 wishes the sound started two updates into standing and stayed live for 17–18 updates. Phase 3 followed the first silent sample by one update. Once phase 4 ended, the timer counted from 15 to zero and the player was free on the following update. R948 had one differing handle sample. With early B, idle returned at +155 or +179 in both scenes. With late B each scene had ten returns at +315 and two at +339. Delaying dismissal did not remove the variation. The experiment did not match individual wishes by text.
- Keep the native dialogue active until it completes. A fixed delay would interrupt some messages and hold the player after others.

### Rechecking the private captures

Run `python tools/compare_dialogue.py A B C D` with the four isolated Vapecord directories. B and A are room references, D and C are the corresponding town runs. R932–938 deliberately report the historical manual, stone and wish differences with a failing exit. Use `--follow-up` for R943–950 to check the stone by response, the wish by phase, the simulated manual prompt, the real fallback and both consoles. It prints raw differences alongside those checks. Add `--strict-audio` to fail on unequal live handles, including the known handheld release difference. These are actor traces, not recordings of the final mix.

Each Pa file contains 3,520 rows of 16 little-endian 32-bit words. Record item, update, pocket 12, menu, actor bytes at 834 and 839 hex, first cue, buttons, bytes at 840, 848 and 8DC, second cue, player clip, actor byte at 5F8, player action and audio field 78. In the randomized follow-ups replace 8DC with the message word at F8. The actor scan stops at 3360. Inject the item at 330, open at 360, touch at 410, confirm at 465 and dismiss at 555. Begin A inputs at 640 with 540 updates between starts. Hold B for five updates every 24 from the indicated offset through +499. Pick up with Y at 3370 and require the original item at 3371. These tests do not save.
