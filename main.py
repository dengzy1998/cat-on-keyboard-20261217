"""Ship the keyboard-cat picture as this entry's single image.

The gag lives in cat.png beside this file: an orange cat planted on
the keyboard, one paw still on a key, denying everything while the
monitor behind it glows with gibberish. A run validates that file
against the gate (whole PNG, 1024x1024, at most 1 MiB) and copies it
unchanged to entry.png in the grader's output directory.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

ENTRY = {
    "asset_name": "cat.png",
    "output_name": "entry.png",
    "side": 1024,
    "max_bytes": 1_048_576,
    "signature": b"\x89PNG\r\n\x1a\n",
}


def asset_bytes() -> bytes:
    root = Path(__file__).resolve().parent
    return (root / ENTRY["asset_name"]).read_bytes()


def png_dimensions(blob: bytes) -> tuple[int, int]:
    if blob[:8] != ENTRY["signature"]:
        raise ValueError("cat.png does not open with the PNG signature")
    offset = 8
    size = None
    finished = False
    while offset + 12 <= len(blob):
        (length,) = struct.unpack(">I", blob[offset : offset + 4])
        kind = blob[offset + 4 : offset + 8]
        payload = blob[offset + 8 : offset + 8 + length]
        (crc,) = struct.unpack(
            ">I", blob[offset + 8 + length : offset + 12 + length]
        )
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != crc:
            raise ValueError(f"PNG chunk {kind!r} has a bad CRC")
        if kind == b"IHDR":
            size = struct.unpack(">II", payload[:8])
        if kind == b"IEND":
            finished = True
            break
        offset += 12 + length
    if not finished or size is None:
        raise ValueError("cat.png is truncated")
    return size


def validate(blob: bytes) -> None:
    if len(blob) > ENTRY["max_bytes"]:
        raise ValueError(f"cat.png is {len(blob)} bytes, over the 1 MiB cap")
    width, height = png_dimensions(blob)
    if (width, height) != (ENTRY["side"], ENTRY["side"]):
        raise ValueError(f"cat.png is {width}x{height}, want 1024x1024")


def output_path() -> Path:
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return Path(folder) / ENTRY["output_name"]


def write_atomically(blob: bytes, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.with_suffix(".png.part")
    staging.write_bytes(blob)
    os.chmod(staging, 0o644)
    os.replace(staging, target)


def main() -> int:
    # Deny everything; emit the evidence exactly as shipped.
    picture = asset_bytes()
    validate(picture)
    write_atomically(picture, output_path())
    return 0


if __name__ == "__main__":
    sys.exit(main())
