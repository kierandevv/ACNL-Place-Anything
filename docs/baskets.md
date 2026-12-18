# Wardrobe baskets and full-pocket swaps

These offline EUR Welcome amiibo 1.5 comparisons used disposable Azahar profiles with scripted touch and button inputs. The test driver supplied items in memory and the game handled the transfers. No trial here saved progress. The pocket and dresser contents on disk, display records and player and building checksum checks passed after the runs.

## Full pockets on a blocked display

R552 and R554 continued the [ground clearance tests](field-actions.md). With a full inventory, choose to swap the apple or lucky clover for a desktop TV. The game places the TV on the original ground tile (41,30). The saved table must stay hidden until the new obstruction is gone, even during the brief period when the ground looks empty.

| Event, zero-based update | Apple | Lucky clover |
|---|---:|---:|
| Ground item temporarily removed | 1138 | 1138 |
| Menu 49 hex opened | 1370 | 1479 |
| Pocket 12 changed | 1513 | 1622 |
| Menu closed | 1520 | 1629 |
| TV landed | 1532 | 1641 |

In R552 the other 29 displays stayed active through the end of the trace. In R554 the driver freed a different pocket at 1920. Y collected the TV at 1968, with the swapped item still in pocket 12. The player stepped clear at 2120. The table came back at 2121, all 32 actors at 2123 and playback state 7 at 2139. The selected song never changed.

## Apple baskets

R557 and R558 used Display on a kiddie wardrobe, then opened storage in a house and in town. For each of the four pairs, the sampled player clip, menu ID, held buttons and exact item words in both pockets and the selected dresser slot agreed for all 1,060 updates from 390 to 1449. The house uses different internal player actions to drive storage. These results cover observable clip and menu timing and item ownership.

| Source and destination | First drag | After storage round trip and final action |
|---|---|---|
| One apple onto one | Basket of two | Split into two singles |
| One onto eight | Basket of nine | Split into one and eight |
| One onto nine | Swapped | Swapped back |
| Six onto six | Three left, nine in destination | Swapped to nine and three |

Splitting two apples produced 00002001 and 00012001 in both scenes. Preserve the game's full item words. A comparison that counts only IDs would miss the high bits. R553 tapped the basket but dismissed the choice with B. R555 confirmed it with A and repeated the split with 29 and 31 active displays. Both layouts survived travel away and back.

R556 used the [32-piece stereo fixture](wardrobe.md#stereo-transfer-on-removal). Swapping a nine-apple basket into the playing stereo's shelf and reversing the swap before closing storage left the original stereo playing. Leaving the basket there returned the stereo to pockets. At menu close, only its display disappeared and playback transferred to the robo stereo without a handle change. Both selections survived distance streaming in memory. The emulator was muted.

## Replay

- For R552 and R554 use the R547 route with pocket 12 filled with 2F28 in both profiles. Press A every 45 updates from 1200 until the swap menu opens. Tap pocket 12 at menu age 80 and confirm at age 125. Move to Z 1007 at 1910 for R552. For R554 move at 1800, free pocket 11 and approach Z 1002 at 1920, press Y at 1960 and step clear at 2120. Use the [field checker](field-actions.md#replay) with the two additional 2,400-row traces. Word 5 stores the complete ground item, 7 the menu ID and 8 the dropped TV tile packed X high and Z low. R554 uses word 12 for pocket 11.
- For the basket tests use zero-based pockets 11 and 12, in that order. Supply the starting items at 340, tap A at 390, drag 11 to 12 at 580, 12 to storage at 730 and storage back to 12 at 880. Each drag lasts 54 updates. Use shelf 2 for the first pair, 8 for the second. Tap pocket 12 at 1040 and confirm at 1150 for R555 and R557. For R558 instead drag 11 to 12 again at 1040. Dismiss at 1290. R556 uses shelf 8 in both profiles and omits the reverse drag and split on the second profile. For R555 and R556 move away at 1480 and return at 1740.
- Use the [wardrobe trace layout](wardrobe.md#repeat-the-checks) with word 9 for pocket 11. R556 instead uses the stereo trace with words 7, 8 and 12 for shelf 8, pocket 11 and shelf 5. R555 and R556 each have 1,900 rows. R557 and R558 each have 1,480.
- Run `python tools/compare_baskets.py TOWN1 TOWN2 HOUSE1 HOUSE2 STORED1 STORED2 PLAYING1 PLAYING2`. Supply the R557–558 town and house directories, then the R555 and R556 directories. The checker also verifies conservation of the ten and twelve apples during the overflow tests.
