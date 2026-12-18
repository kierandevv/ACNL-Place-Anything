# Clearing weeds, holes and patterns over stored furniture

When a weed, hole or design blocks a saved display, clear the tile as usual and step clear of the [collision boundary](ground-restore.md#player-clearance-on-return). The mod can restore a table and its contents on the spot. If pockets are full, cancelling the pickup keeps the display in storage. Removing a weed needs no free pocket.

## What failed

In isolated EUR Welcome amiibo 1.5 Azahar tests, R542 pulled two weeds and R543 pulled a clover. The map cleared but the table stayed hidden. R544 found the same issue with a lucky clover and R545 with a hole and a design. The previous retry watched only ordinary pickup action 61. The stereo's song remained saved but could only resume after another trip.

The change tracks the ground coordinate from the game's [player action data](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/Ac/dAcPlayer_ActionPosition.h) and distinguishes [pickup results](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/include/fgobj/fgobj_Api.h#L29-L37). All offsets below are bytes relative to player +0x8CA.

| Action | XZ | Retry condition |
|---|---|---|
| 61 ordinary pickup | 4,5 | Ground layer at 6 and ordinary result 1 at 7 |
| 64 pull weed | 4,5 | No layer byte. The position starts at 6 |
| 65 and 66 show a find | 4,5 | Successful result 3 at 6. Wait through put-away 62 |
| 82 shovel fill, 93 foot fill or erase | 0,1 | Finish the action, then check the tile |

Full pockets and release requests can temporarily clear a tile. For instance, in R547 the fruit disappeared at 1138, the player returned to idle at 1324 and the fruit reappeared at 1343. A ground check at idle alone would be premature. A refusal never arms the retry and action 63 cancels a pending check. The code reuses the two coordinate bytes in the streaming state. It queries the field once after the action, then uses the normal footprint, ownership, clearance and capacity checks.

## Results

Both muted profiles used the [32-piece layout](wardrobe.md#stereo-transfer-on-removal). Three displays depended on the table. In the blocked state the other 29 stayed live. The second stereo stayed silent and the stored stereo retained its song throughout. These tests read playback state and handles. They did not measure speaker output.

| Trial | First profile | Second profile |
|---|---|---|
| R546 | Kicked hole closed. All 32 at 1181, music at 1197 | Erased pattern. All 32 at 1453, music at 1469 |
| R547 | Cancelled full-pocket fruit pickup, then freed a slot and retried | Found lucky clover 00C9, pocket received 2959. Both profiles reached 32 at 1923 and music at 1939 |
| R548 | Filled hole with shovel. All 32 at 1186, music at 1202 | Net swing left hole intact. Group stayed hidden through second distance return |
| R550 | Declined lucky clover with full pockets. Clover returned at 1429. Successful retry gave 2959 at 1951 | Pulled weed with full pockets. Existing pocket item unchanged |
| R551 | Weeds 007C, 007D and clover 00CC | Weeds 007E, 007F and control fruit 2001 |

R551 restored all 32 within three samples of stepping clear on all six passes. Playback state 7 returned at +19. The previous R549 driver accidentally returned early at 350 and injected the first weed under an active table. Its results were discarded. The checker rejects R549 and both pre-fix R545 traces. Both profiles retained their original on-disk pocket, dresser and layout contents and passed player and building checksum checks. The trials used in-memory obstacles without saving. See [full-pocket swaps](baskets.md) for the exchange path. Arbitrary external map edits and new public works projects remain separate checks.

## Replay

Start with the [R532 setup and sample format](ground-restore.md#reproduction). Use the ordinary game controls through a disposable input driver. Put obstacles on (41,30) while the group is unloaded. Samples are zero-based. Hold each button for four polls.

- R546 and R548 return to Z 1040 at 790. Move to Z 1008 at 1090, except Z 1002 for the pattern. For R546 use Y at 1130 with 009E or 009D. For R548 use D-pad right or left at 910 for the shovel or net and A at 1130. Step to Z 1007 at 1450. Repeat the R540 distance return. In word 8 record the word at player +0x8C8. Word 7 holds the word at +0x8CC for R546 or pocket 1 for R548.
- R547 and R550 return at Z 1007. Fill pocket 12 in memory with 2F28 at 1020 except in the second R547 profile. Move to Z 1002 at 1090 and press Y at 1130. Tap B every 45 updates from 1200 through 1639 to decline or advance. In the first profile free slot 12 at 1710 and retry at 1740. Step clear at 1920 for R547. For R550 step clear at 1450, approach again at 1690 on the first profile, advance dialogue from 1830 every 45 updates until 2200 and step clear at 2250. Words 7 and 8 record the words at +0x8CC and +0x8D0.
- R551 starts three 900-update cycles at 300, 1200 and 2100. Move away at +0, insert at +195, return at +250, approach Z 1002 or 976 at +460, press Y at +510 and step to Z 1007 at +660. Record player XZ in words 7 and 8.

Run `python tools/compare_field_actions.py FIRST_DIRECTORY SECOND_DIRECTORY` with Pa546.bin, Pa547.bin, Pa548.bin, Pa550.bin, Pa551.bin, Pa552.bin and Pa554.bin. Use 2,400 samples each and 3,000 for R551.
