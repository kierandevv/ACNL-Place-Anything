# Floor model comparisons on EUR Welcome amiibo 1.5

We checked the catalogue against the earlier item columns in the comparison tables and the observed list in tools/catalog.py. Of 1,654 floor candidates, 785 lacked either kind of record. This identifies gaps in the tables. Some of these models may have appeared in other tests. Wall variants have a separate test plan.

## Display, A and Y

[Paired results](floor-sweep.csv) cover 556 of these models. All 556 now have a paired Display and pickup with matching reach and pickup clips, low state byte and furniture cue starts during interaction. That does not cover every orientation, customization, sound duration or rendered effect.

- R1291 used 80 items including lights, displays and moving decorations. Tap A at updates 280 and 368 for five updates each and Y at 450 in a 520-update trial. R1292–97 used 476 more models with one tap at 280 and pickup at 330 of 400. Open pockets at 15, select slot 12 at 65, choose Display at 120 and face the actor at 260.
- The initial room logger mistook an existing 2DE9 for the test item. R1298 excluded existing actors. An unrelated action 42 interrupted 2AE2, 2AE4 and 2AF0 in the house. R1304 repeated these with controls and three hold lengths. Invalid rows remain visible.
- Twelve class-1 floor decorations incorrectly accepted A outdoors. A tap started clip 159 and could change the actor state. In the house the player ignored the same pieces. R1307 varied approach distance. All twelve share bit 0x04 of byte 4 in ItemIndoor. Both A paths now defer to the game's normal action for this combination. The check excludes upper pieces and other classes. Y still picks up the item.
- R1308 tested the rule and R1311 repeated it in the integrated build. All 36 pairs in R1311 matched, including five and fourteen updates of A and a 46-update hold with right input on updates 306–314. The player could walk without grabbing. This checks the normal A path. A held tool still needs its own gameplay test.
- A duration row means a sound handle was active for different lengths with matching starts. Of 29 such pairs across 22 IDs, 21 differed by a single update. For 2D7C, 2D7D and 2E7B the difference reached 11 updates and varied across taps within one scene. Measure repeat distributions before changing native sound timing.

Run `python tools/compare_floor_sweep.py A B C D U V Y Z 0 1 2 3 --output results.csv` using private trace directories. Each trial records 16 little-endian words per update in order. They hold item, sample index, slot 12, input, clip, actor phase, state at 834 hex, two actor cues, actor address, field 61C hex, four player cues and player action. Only measurements go in the repository. Review rows preserve the pre-fix differences.
