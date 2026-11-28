"""Generate dashboard PNG icons with Python's standard library only."""
import struct
import zlib
from pathlib import Path

def chunk(tag, data):
    return struct.pack('!I', len(data)) + tag + data + struct.pack('!I', zlib.crc32(tag + data))

def icon(size):
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            # Blue field, white server rack and blue indicator lights; artwork stays
            # inside the central 80% safe zone of maskable icons.
            px, py = x / size, y / size
            white = .25 <= px < .75 and any(a <= py < a + .12 for a in (.28, .44, .60))
            light = .30 <= px < .35 and any(a + .035 <= py < a + .085 for a in (.28, .44, .60))
            row.extend((15, 98, 254) if not white or light else (255, 255, 255))
        rows.append(row)
    data = b''.join(rows)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!IIBBBBB', size, size, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(data, 9)) + chunk(b'IEND', b'')

for n in (180, 192, 512):
    (Path(__file__).resolve().parent.parent / 'web' / f'icon-{n}.png').write_bytes(icon(n))
