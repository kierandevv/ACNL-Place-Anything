"""Read-only comparison of outdoor placements with EUR WA dresser items."""
import argparse
from pathlib import Path
import struct

from check_recovery import crc32c, inventories


def fingerprint(data):
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & 0xffffffff
    return value


def decode(data, key, slot):
    if len(data) < 16:
        raise ValueError("Short header")
    magic, resident, generation = struct.unpack_from("<4sII", data)
    version = magic[3]
    if magic[:3] != b"PLA" or len(data) != {1: 46, 2: 46, 3: 256, 4: 256, 5: 1816}.get(version):
        raise ValueError("Unknown format or wrong length")
    if resident != key or not generation or generation % 2 != slot:
        raise ValueError("Resident or generation mismatch")
    if fingerprint(data[:-4]) != int.from_bytes(data[-4:], "little"):
        raise ValueError("Layout checksum failed")
    records = {}
    music = False
    entries = list(struct.iter_unpack("<I6B", data[12:-4]))
    tops = set()
    for item, x, z, flags, pocket, shelf, height in entries:
        if version >= 4 and x & 128:
            x &= 127
            if not item or not 1 <= height <= len(entries) or (x, z) in tops:
                raise ValueError("Invalid tabletop placement")
            base = entries[height-1]
            if not base[0] or base[1] & 128:
                raise ValueError("Missing table or nested placement")
            tops.add((x, z))
            height = base[6]
        power = (flags >> 2) & 3
        song = (flags >> 4) | (pocket & 240)
        if power > 2 or song > 91 or (power and song) or ((power or song) and (version == 1 or not item)):
            raise ValueError("Invalid state")
        if not item:
            continue
        box = 0x21e4 <= (item & 65535) <= 0x223e
        if box and (song or power):
            raise ValueError("Unexpected saved music box state")
        if not ((box or 0x29df <= (item & 65535) <= 0x30cb) and 16 <= x < 96 and 16 <= z < 80 and
                shelf < 180 and height <= 248 and shelf not in records) or (song and music):
            raise ValueError("Invalid placement or duplicate reservation")
        music = music or bool(song)
        records[shelf] = (item, x, z, flags & 3, power, song)
    return generation, records


def supports(data):
    """Map dresser slots to their support slots after decode validation."""
    if data[3] not in (4, 5):
        return {}
    entries = list(struct.iter_unpack("<I6B", data[12:-4]))
    return {entry[5]: entries[entry[6]-1][5] for entry in entries if entry[1] & 128}


def pending_candidate(raw, key, stamp, dresser, current):
    """Return a newer, save-matched pending layout without modifying either file."""
    if len(raw) != 1828 or fingerprint(raw[:-4]) != int.from_bytes(raw[-4:], "little"):
        raise ValueError("Pending layout damaged")
    if not any(stamp) or struct.unpack_from("<II", raw, 1816) != stamp:
        return None
    data = raw[:1816]
    generation, records = decode(data, key, data[8] & 1)
    if generation <= current:
        return None
    for shelf, record in records.items():
        if struct.unpack_from("<I", dresser, shelf*4)[0] != record[0]:
            raise ValueError("Pending dresser reservation mismatch")
    return generation, records, supports(data)


def check_buildings(data):
    start, size = 0x4be80, 0x44b8
    if len(data) < start + 4 + size or struct.unpack_from("<I", data, start)[0] != crc32c(
            data[start+4:start+4+size]):
        raise ValueError("Building checksum failed")


def check_town(data):
    # The project lives in SvTownData, outside the building table's CRC.
    start, end = 0x53424, 0x71900
    if len(data) < end or struct.unpack_from("<I", data, start)[0] != crc32c(data[start+4:end]):
        raise ValueError("Town checksum failed")
    state = data[0x6e2a6]
    if not state:
        return None
    kind, x, z = struct.unpack_from("<HBB", data, 0x6e2b0)
    return state, kind & 255, x, z


def resident_key(data, player):
    """Mirror outdoor::residentKey for one numbered EUR WA player record."""
    if player not in range(1, 5):
        raise ValueError("Expected a resident slot from 1 to 4")
    start = 0x5646 + (player - 1) * 0xa480
    identity = data[start:start+44]
    if len(identity) != 44 or not any(identity[:2]) or not any(identity[22:24]):
        raise ValueError(f"Player {player} has no valid resident or town ID")
    key = fingerprint(identity)
    if not key:
        raise ValueError(f"Player {player} has a reserved layout key")
    return key


def audit(garden, directory, player, expected=None, buildings=False):
    data = garden.read_bytes()
    key = resident_key(data, player)
    dresser = inventories(data)[f"Player {player} dresser"]
    if buildings:
        check_buildings(data)
        project = check_town(data)
        print("Building and town checksums valid")
        if project:
            state, kind, x, z = project
            print(f"Public works record {kind:02X} at ({x}, {z}), state {state}")
    candidates = []
    for slot in range(2):
        path = directory / f"Outdoor-{key:08X}-{slot}.bin"
        if path.exists():
            try:
                raw = path.read_bytes()
                candidates.append((*decode(raw, key, slot), supports(raw)))
            except (OSError, ValueError) as error:
                print(f"Invalid slot {slot} — {error}")
    pending = directory / f"Outdoor-{key:08X}.pending"
    if pending.exists():
        base = 0xa0 + (player-1)*0xa480
        stamp = tuple(struct.unpack_from("<I", data, base+offset)[0] for offset in (0, 0x6b88))
        newest = max((entry[0] for entry in candidates), default=0)
        try:
            staged = pending_candidate(pending.read_bytes(), key, stamp, dresser, newest)
            if staged:
                print("Recovery pending — showing the matching staged layout")
                candidates.append(staged)
        except (OSError, ValueError) as error:
            print(f"Ignored pending copy — {error}")
    if not candidates:
        raise ValueError("No usable matching layout")
    generation, records, tables = max(candidates)
    print(f"Generation {generation}, {len(records)} placements, eight player checksums valid")
    if expected is not None and len(records) != expected:
        raise ValueError(f"Expected {expected} placements, found {len(records)}")
    missing = 0
    for shelf, (item, x, z, turn, power, song) in records.items():
        intact = struct.unpack_from("<I", dresser, 4*shelf)[0] == item
        missing += not intact
        layer = f"on support in slot {tables[shelf]+1}, " if shelf in tables else ""
        print(f"{item:08X} at ({x}, {z}) turn {turn} power {power} song {song} "
              f"{layer}slot {shelf+1} {'OK' if intact else 'MISMATCH'}")
    if missing:
        raise ValueError(f"{missing} dresser reservations no longer match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("garden", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--player", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--expect-count", type=int, help="Require this many saved placements")
    parser.add_argument("--buildings", action="store_true", help="Verify building and town CRC32C and report project state")
    args = parser.parse_args()
    try:
        audit(args.garden, args.directory, args.player, args.expect_count, args.buildings)
    except (OSError, ValueError) as error:
        parser.error(str(error))
