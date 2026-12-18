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

The village map used to delay the picker until update 20. R382 started closing it on tap release, reaching 17. R387–388 advanced the map and list exit animations together, leaving menu creation and teardown to the game. This brought the picker to 13 outdoors versus 10 indoors. The lid state still starts at 8 versus 7. The first lid cue matched at 9. No service starts on button-down, when a sustained press could still become a grab.

R388 selected a pine chair and exotic bureau in slots 14 and 15, checked mask C000 and confirmed on each of eight models. Both disappeared at update 168. R390 filled every free pocket after Display, including slot 12, and repeated confirmation. Every case went from zero to two free slots, then to one when Y returned the bin to slot 14. Slot 12 kept its replacement item. These are disposable fixtures. Restricted items, other residents and saved disposal outcomes require separate checks.

[Dialogue and disposal traces](dialogue.csv) show the last return to idle, menu transitions in decimal, cached cues in hex and differing player clip samples. Count the first sampled A poll as 1. R386 tapped B for five polls every 24 updates beginning at 81. R388 selected the two pockets by touch, confirmed, retried A during the lid animation and dismissed any reopened picker with B. All 23 cases recovered their displayed item. This measures interaction paths, not every possible line of text or game reward.

All four profiles were shut down and checked against their backups. Pockets, dresser inventories and outdoor layout files were unchanged. No pending writes remained.
