#!/usr/bin/env python3
"""Write the wordless vacuum-vs-sock standoff to /output/entry.png.

The picture: a round robot vacuum in a tilted cowboy hat, side brush
raised like a gunslinger's hand, faces one lone striped sock in a red
bandana standing its ground on a living-room rug at high noon, dust
bunnies drifting between them. No words; neither side blinks first.

Contract: the bundled ``standoff.png`` next to this file is validated
(PNG signature, IHDR chunk with matching CRC and sane fields,
each dimension within the 1024-per-side gate, 1 MiB size cap)
and then copied byte-for-byte to ``entry.png`` in the
output directory. The image is never re-encoded, so it cannot drift.
"""

import os
import shutil
import struct
import zlib
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "standoff.png"

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IHDR_LENGTH = 13
IHDR_TYPE_OFFSET = 12
MAX_BYTES = 1_048_576  # gate cap: 1 MiB
MAX_SIDE = 1024  # gate cap: 1024x1024 pixels


def check_source() -> None:
    """Fail loudly rather than hand the gate a broken or oversized image."""
    if not SOURCE.is_file():
        raise FileNotFoundError(f"bundled artwork missing: {SOURCE}")
    data = SOURCE.read_bytes()
    if not data:
        raise ValueError(f"{SOURCE.name} is empty")
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError(f"{SOURCE.name} is not a PNG (bad signature)")
    if len(data) > MAX_BYTES:
        raise ValueError(f"{SOURCE.name} is {len(data)} bytes, over the 1 MiB cap")
    # 8-byte signature + 4 length + 4 type + 13 IHDR data + 4 CRC.
    if len(data) < 33:
        raise ValueError(
            f"{SOURCE.name} is truncated ({len(data)} bytes, "
            "need at least 33 for a complete IHDR chunk)"
        )
    (chunk_length,) = struct.unpack(">I", data[8:12])
    if chunk_length != IHDR_LENGTH or data[IHDR_TYPE_OFFSET:16] != b"IHDR":
        raise ValueError(f"{SOURCE.name} has no valid IHDR chunk")
    (stored_crc,) = struct.unpack(">I", data[29:33])
    if zlib.crc32(data[IHDR_TYPE_OFFSET:29]) & 0xFFFFFFFF != stored_crc:
        raise ValueError(f"{SOURCE.name} has a corrupt IHDR chunk (CRC mismatch)")
    width, height = struct.unpack(">II", data[16:24])
    if width == 0 or height == 0:
        raise ValueError(f"{SOURCE.name} has zero dimensions ({width}x{height})")
    # Gate is per-side (each side <= 1024); square is not required.
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            f"{SOURCE.name} is {width}x{height}, over the gate "
            f"(each side must be <= {MAX_SIDE})"
        )
    bit_depth, color_type, compression, filter_method, interlace = data[24:29]
    if bit_depth not in (1, 2, 4, 8, 16) or color_type not in (0, 2, 3, 4, 6):
        raise ValueError(
            f"{SOURCE.name} has invalid IHDR bit depth/color type "
            f"({bit_depth}/{color_type})"
        )
    if compression != 0 or filter_method != 0 or interlace not in (0, 1):
        raise ValueError(
            f"{SOURCE.name} has invalid IHDR compression/filter/interlace "
            f"({compression}/{filter_method}/{interlace})"
        )


def output_dir() -> Path:
    """Resolve where entry.png goes.

    ``ENTRY_OUTPUT_DIR`` overrides the location (used for local tests);
    otherwise prefer the gate's ``/output`` and fall back to a local
    ``output/`` folder when ``/output`` is not writable.
    """
    override = os.environ.get("ENTRY_OUTPUT_DIR")
    if override:
        path = Path(override)
        path.mkdir(parents=True, exist_ok=True)
        return path
    path = Path("/output")
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        path = Path("output")
        path.mkdir(parents=True, exist_ok=True)
    return path


def main() -> None:
    check_source()
    destination = output_dir() / "entry.png"
    # copyfile copies bytes only (no re-encode), preserving the artwork.
    shutil.copyfile(SOURCE, destination)


if __name__ == "__main__":
    main()
