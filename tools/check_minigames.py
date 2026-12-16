"""Check the EUR WA minigame checksum and compare per-resident data without editing saves."""
import argparse
from pathlib import Path
import struct

from check_recovery import inventories


def checksum(payload):
    # nn::util::Crc32Msb with seed 0, distinct from player CRC32C.
    value = 0
    for byte in payload:
        value ^= byte << 24
        for _ in range(8):
            value = ((value << 1) & 0xffffffff) ^ (0x04c11db7 if value >> 31 else 0)
    return value ^ 0xffffffff


def coupon_values(data, player=1):
    """Return the current balance and total of the five pending CAT Machine amounts."""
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
    return values[0], sum(values[1:])


def check_claim(before, after, player=1):
    if records(before) != records(after) or puzzle(before) != puzzle(after):
        raise ValueError('Minigame progress changed during collection')
    balance, pending = coupon_values(before, player)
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
    parser.add_argument('--game', choices=('island', 'puzzle', 'claim'), default='island')
    args = parser.parse_args()
    try:
        before, after = args.before.read_bytes(), args.after.read_bytes()
        if args.game == 'claim':
            count = check_claim(before, after, args.player)
            print(f'Player {args.player} collected {count} coupons. No pending balance. Both games unchanged.')
        elif args.game == 'puzzle':
            count = compare_puzzle(before, after)
            print(f'Puzzle League changed {count} bytes. Island records unchanged.')
        else:
            count = compare(before, after, args.player)
            print(f'Player {args.player} changed {count} island bytes. Other residents and Puzzle League unchanged.')
    except (OSError, ValueError) as error:
        parser.error(str(error))
