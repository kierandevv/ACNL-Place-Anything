# Engine findings

## Evidence and limits

**S1, source.** [ACNL decompilation cee95bb](https://github.com/RedShyGuy/acnl-decomp/tree/cee95bb59b3a96955e5037a191bf8f6a3c5cb728) targets USA 1.5. See [BsFtrMgr](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsFtrMgr.cpp), [placement menu](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Bs/dBsMenuItem.cpp#L2668-L2688) and [chair stubs](https://github.com/RedShyGuy/acnl-decomp/blob/cee95bb59b3a96955e5037a191bf8f6a3c5cb728/src/Ac/dAcFtrChair.cpp). The indoor path finds a place, requests an actor and clears the inventory slot. Reusing the last step prematurely could lose an item. The prototype skips it.

**E1, static ARM analysis.** Capstone 5.0.9 on the locally installed EUR WA update. Run tools/verify.py against the raw uncompressed .code or the local readable update container. SHA-256 of .code is b8093e0e6f13c6b37e7c42f6daf50b4d385e63e12e3c6ef1fb3a0de9684a59cc. The version string is Ver. 1.5. The separate cartridge dump failed this match. No game bytes are needed in the repository.

| Meaning inferred from S1 and E1 | EUR virtual address | Evidence |
|---|---|---|
| Stage byte | 0x95733A | 0x2F73AC loads byte at base + 2 |
| Capacity table | 0x88919C | 0x5B6528 indexes words by stage. Village 38, first home 48 |
| Furniture singleton | 0x94F320 | 0x68FFCC loads base, then reads +4. Initialization stores at +4 at 0x690624 |
| Work pool | 0x98AF24 | 0x690270 loads pool for 0x693BAC. Size, count and buffer are consecutive words |
| Furniture pointer table | 0x9C7A14 | 0x4E9718 returns base. 0x745214 counts nonzero pointers and subtracts from capped capacity |
| Manager update | 0x693838 | Walks flying item range +0x410 to +0x4A0. Matches USA Calc structure |
| Furniture factory | 0x68FFC4 | Reads placement type +8, checks stage and capacity, selects process via item field +0x11 and calls 0x57B50C |
| Inventory call site | 0x1A01AC | Direct branch with link to factory. USA factory is 0x690F8C. No global region delta assumed |

The actor table contains 40 size words at 0x846E3C. The largest is 2,936 bytes, rounded to 2,944. The expected village work pool is 111,872 bytes. This is shared capacity. It excludes models, textures, animation, sound and other heaps. Four free slots after a test placement is a provisional guard, not a measured safe limit.

## Experiment

The lab entry checks selected instructions and literals at runtime. The offline verifier checks the entire file hash. After explicit confirmation it hooks the manager update and attempts one factory call on the game thread. Its 12-byte argument contains the raw lab chair ID 0x2B42, x, z, orientation zero, ground layer, default type and padding. The request uses a static buffer and one registry slot. Position, scene, room, item cell, locks, offline status and capacity are checked again before dispatch. The hook stays installed until exit, forwarding the original update. No field item or inventory mutation is explicitly requested.

**Unknowns.** A returned pointer can precede initialization. The game may require a backing field entry or an indoor module for rendering or interaction. Empty ground does not prove usable terrain. The game may modify state internally. There is no runtime proof of actor lifetime, seating, performance or save safety. The first test intentionally limits exposure to a single request per boot.
