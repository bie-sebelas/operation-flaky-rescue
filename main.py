"""Operation Flaky Rescue: one hamster, one enormous croissant.

Wordless means the picture does all the talking, so this program only
has to deliver it intact: verify the JPEG really is the square frame
the gate asks for, copy it into the output slot, and confirm the copy
hashes identically before anyone judges the rescue.
"""

import hashlib
import os
import shutil
from pathlib import Path

PHOTO = Path(__file__).resolve().parent / "entry.jpg"
SIDE = 1024


def frame_size(raw: bytes) -> tuple[int, int]:
    """Return (width, height) from the JPEG start-of-frame segment."""
    assert raw[:2] == b"\xff\xd8", "missing JPEG start-of-image marker"
    assert raw[-2:] == b"\xff\xd9", "missing JPEG end-of-image marker"
    pos = 2
    while pos + 4 <= len(raw):
        assert raw[pos] == 0xFF, f"expected marker prefix at byte {pos}"
        at = pos + 1
        while at < len(raw) and raw[at] == 0xFF:
            at += 1  # encoders may pad with extra 0xFF fill bytes
        assert at < len(raw), "file ends inside a marker"
        code = raw[at]
        if code in (0xC0, 0xC1, 0xC2):
            tall = int.from_bytes(raw[at + 4 : at + 6], "big")
            wide = int.from_bytes(raw[at + 6 : at + 8], "big")
            return wide, tall
        if code == 0xDA:
            break  # compressed scan started; no frame header will follow
        if code == 0x01 or 0xD0 <= code <= 0xD9:
            pos = at + 1  # standalone markers carry no length field
            continue
        length = int.from_bytes(raw[at + 1 : at + 3], "big")
        assert 2 <= length and at + 1 + length <= len(raw), "segment overruns"
        pos = at + 1 + length
    raise AssertionError("no start-of-frame segment in entry.jpg")


def main() -> None:
    raw = PHOTO.read_bytes()
    # Big enough to be the real picture, small enough for the gate.
    assert 300_000 <= len(raw) <= 600_000, len(raw)
    wide, tall = frame_size(raw)
    assert (wide, tall) == (SIDE, SIDE), (wide, tall)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    landed = out_dir / "entry.png"
    shutil.copyfile(PHOTO, landed)
    # The hamster hauls the whole croissant or nothing: bytes must match.
    assert landed.stat().st_size == len(raw)
    assert hashlib.sha256(landed.read_bytes()).digest() == hashlib.sha256(raw).digest()


if __name__ == "__main__":
    main()
