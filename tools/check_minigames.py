"""Check the EUR WA minigame checksum and compare per-resident data without editing saves."""
import argparse
from collections import Counter
from pathlib import Path
import struct

from check_recovery import crc32c, inventories


def checksum(payload):
    # nn::util::Crc32Msb with seed 0, distinct from player CRC32C.
    value = 0
    for byte in payload:
        value ^= byte << 24
        for _ in range(8):
            value = ((value << 1) & 0xffffffff) ^ (0x04c11db7 if value >> 31 else 0)
    return value ^ 0xffffffff


def attachments(data, player=1):
    """Count item IDs only. Never read out message text or personal details."""
    if len(data) != 0x89b00 or player not in range(1, 5):
        raise ValueError('Expected a WA save and resident 1 to 4')
    if crc32c(data[0x73958:0x89ae0]) != struct.unpack_from('<I', data, 0x73954)[0]:
        raise ValueError('Invalid shared storage checksum')
    result = {}
    for name, start, size in [('mailbox', 0x73958+(player-1)*0x1b88, 10),
                              ('shared letter pool', 0x7bdf8, 80)]:
        ids = (struct.unpack_from('<H', data, start+slot*0x280+0x274)[0]
               for slot in range(size))
        result[name] = Counter(item for item in ids if item != 0x7ffe)
    return result


def new_attachments(before, after, player=1):
    old, new = attachments(before, player), attachments(after, player)
    return {name: new[name] - old[name] for name in new}


def check_gifts(before, after, player=1):
    """Verify a controlled transfer of both fruit-panel prizes into pockets."""
    if records(before) != records(after) or puzzle(before) != puzzle(after):
        raise ValueError('Minigame progress changed during gift collection')

    def counts(data):
        mail = attachments(data, player)
        offset = (player - 1) * 0xa480
        carried = Counter(struct.unpack_from('<H', data, offset+0x70a8+i*0x280+0x274)[0]
                          for i in range(10))
        items = Counter(struct.unpack_from('<16I', data, offset+0x6c70))
        return mail['mailbox'], carried, items

    old, held, pockets = counts(before)
    new, letters, current = counts(after)
    for item in (0x248f, 0x23e7):
        if (old[item], held[item], new[item], letters[item], current[item]-pockets[item]) != (1, 0, 0, 0, 1):
            raise ValueError(f'Expected one mailbox gift {item:04X} transferred to pockets')


def coupon_fields(data, player=1):
    """Wallet followed by the five pending CAT Machine fields."""
    if player not in range(1, 5):
        raise ValueError('Expected player 1 to 4')
    inventories(data)
    base = 0x8dbc + (player-1) * 0xa480
    values = []
    for pos in range(base, base+48, 8):
        word, salt, shift, check = struct.unpack_from('<IHBB', data, pos)
        if shift > 28 or (sum(data[pos:pos+4])+0xba) & 255 != check:
            raise ValueError('Invalid coupon value')
        rotated = word << (28-shift)
        values.append((rotated + (rotated >> 32) - salt - 0x8f187432) & 0xffffffff)
    return values


def coupon_values(data, player=1):
    values = coupon_fields(data, player)
    return values[0], sum(values[1:])


def check_claim(before, after, player=1, bonus=None):
    if records(before) != records(after) or puzzle(before) != puzzle(after):
        raise ValueError('Minigame progress changed during collection')
    fields = coupon_fields(before, player)
    balance, pending = fields[0], sum(fields[1:])
    if bonus is not None:
        # Single-source EUR WA saves with the award named by the CAT Machine.
        slot = {'island': 4, 'puzzle': 5}.get(bonus)
        if slot is None or not pending or fields[slot] != pending:
            raise ValueError('Expected only the selected minigame bonus')
    current, remaining = coupon_values(after, player)
    if not pending or remaining or current != balance + pending:
        raise ValueError('Expected the full pending amount to be credited once')
    return pending


def puzzle(data):
    # WA keeps Puzzle League separately, including shared mode unlocks.
    inventories(data)
    block = data[0x52c30:0x53424]
    if checksum(block[4:]) != struct.unpack_from('<I', block)[0]:
        raise ValueError("Invalid Puzzle League checksum")
    return block[4:]


def check_story(before, after):
    """Check an isolated WA Story advance with an existing Easy score."""
    changed = compare_puzzle(before, after)
    # Observed in the first resident's EUR WA Story run. Treat fields as
    # regression markers, without assigning them a meaning for other modes.
    start, end = (struct.unpack_from('<II', data, 0x52c34) for data in (before, after))
    # The first field resets after the final match. The second keeps 7.
    if not (start[0] == start[1] < end[1] <= 7 and
            end[0] == (0 if end[1] == 7 else end[1])):
        raise ValueError('Unexpected Story checkpoint transition')
    score, = struct.unpack_from('<I', before, 0x52c9c)
    if not score or before[0x52c9c:0x52ca0] != after[0x52c9c:0x52ca0]:
        raise ValueError('Missing or changed Easy leaderboard entry')
    return start[1], end[1], score, changed


def easy_scores(data):
    """Five displayed Easy scores. Ignore the variable word after each score."""
    puzzle(data)
    scores = tuple(struct.unpack_from('<I', data, 0x52c9c+8*i)[0] for i in range(5))
    if scores != tuple(sorted(scores, reverse=True)):
        raise ValueError('Unsorted Easy leaderboard')
    return scores


def check_replay(before, after):
    """Check adjacent replay checkpoints after a previous Story clear."""
    compare_puzzle(before, after)
    (start, prior), (end, best) = (struct.unpack_from('<II', data, 0x52c34)
                                   for data in (before, after))
    if prior != 7 or best != 7 or not 0 <= start < end <= 6 or end != start + 1:
        raise ValueError('Expected the next Story replay checkpoint')
    scores = easy_scores(before)
    if not scores[0] or scores != easy_scores(after):
        raise ValueError('Missing or changed Easy leaderboard during replay')
    return start, end


def check_score(before, after):
    """Require one new first-place result with no change to Story or island data."""
    compare_puzzle(before, after)
    if before[0x52c34:0x52c3c] != after[0x52c34:0x52c3c]:
        raise ValueError('Story checkpoint changed during Score Attack')
    old, new = easy_scores(before), easy_scores(after)
    if new[0] <= old[0] or new[1:] != old[:-1]:
        raise ValueError('Expected a new high score and retained earlier results')
    return old[0], new[0]


def compare_puzzle(before, after):
    if records(before) != records(after):
        raise ValueError("Island data changed during Puzzle League test")
    changed = sum(x != y for x, y in zip(puzzle(before), puzzle(after)))
    if not changed:
        raise ValueError("No Puzzle League changes")
    return changed


def records(data):
    inventories(data)
    block = data[0x5033c:0x52c30]
    stored, count = struct.unpack_from('<II', block)
    if checksum(block[4:]) != stored or count != 4:
        raise ValueError("Invalid WA minigame block")
    # SvMinigameData groups fields by type. Each group has four residents.
    fields = [(8, 16), (0x48, 0x9d8), (0x27a8, 9), (0x27cc, 0x36)]
    fields.extend((base, 4) for base in range(0x28a4, 0x28f4, 16))
    return [b''.join(block[start+size*i:start+size*(i+1)] for start, size in fields)
            for i in range(4)]


def compare(before, after, player=1):
    if player not in range(1, 5):
        raise ValueError('Expected player 1 to 4')
    if puzzle(before) != puzzle(after):
        raise ValueError('Puzzle League data changed during island test')
    previous, current = records(before), records(after)
    changes = [sum(x != y for x, y in zip(old, new)) for old, new in zip(previous, current)]
    if not changes[player-1]:
        raise ValueError('No minigame changes for the selected player')
    if sum(changes) != changes[player-1]:
        raise ValueError('Another resident also changed')
    return changes[player-1]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    parser.add_argument('--player', type=int, default=1)
    parser.add_argument('--game', choices=('island', 'puzzle', 'claim', 'story', 'gifts', 'score', 'replay'), default='island')
    parser.add_argument('--bonus', choices=('island', 'puzzle'),
                        help='Require an isolated CAT Machine bonus from this game during claim')
    parser.add_argument('--mail', action='store_true', help='Also report increases in attached item counts')
    args = parser.parse_args()
    if args.bonus and args.game != 'claim':
        parser.error('--bonus requires --game claim')
    try:
        before, after = args.before.read_bytes(), args.after.read_bytes()
        if args.game == 'gifts':
            check_gifts(before, after, args.player)
            print('Fruit-panel wall and floor collected once each. Both games unchanged.')
        elif args.game == 'replay':
            start, end = check_replay(before, after)
            print(f'Replay advanced from {start} to {end}. Prior clear, Easy scores and island records retained.')
        elif args.game == 'score':
            old, new = check_score(before, after)
            print(f'Easy high score {old} to {new}. Story and island records unchanged.')
        elif args.game == 'story':
            start, end, score, changed = check_story(before, after)
            print(f'Story checkpoint advanced from {start} to {end}. Easy score {score} retained. '
                  f'{changed} Puzzle League bytes changed.')
        elif args.game == 'claim':
            count = check_claim(before, after, args.player, args.bonus)
            print(f"Player {args.player} collected {count} coupon{'' if count == 1 else 's'}. "
                  "No pending balance. Both games unchanged.")
        elif args.game == 'puzzle':
            count = compare_puzzle(before, after)
            print(f'Puzzle League changed {count} bytes. Island records unchanged.')
        else:
            count = compare(before, after, args.player)
            print(f'Player {args.player} changed {count} island bytes. Other residents and Puzzle League unchanged.')
        if args.mail:
            for name, gained in new_attachments(before, after, args.player).items():
                items = ', '.join(f'{item:04X} x{n}' for item, n in sorted(gained.items()))
                print(f'{name} increases = {items or "none"}')
    except (OSError, ValueError) as error:
        parser.error(str(error))
