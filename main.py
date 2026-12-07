"""Entrypoint for make.fun bounty
u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c
("Astral Age Sprint: One Minute of Star Magic").

Copies keyframes.jpg — the sheet of 8 stills from video.mp4, made with the
kit's exact ffmpeg commands — to /output/entry.png and prints that path.
The judge sees this sheet: 8 stills of the 60-second vertical pilot, in
time order, 4 across and 2 down.
"""

import os
import shutil
import struct

MAX_BYTES = 1_048_576  # the gate's cap for /output/entry.png
MAX_WIDTH = 1024
MAX_HEIGHT = 1024


def sheet_path():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "keyframes.jpg")


def jpeg_size(path):
    """Read a JPEG's pixel dimensions from its SOF marker (stdlib only)."""
    with open(path, "rb") as f:
        data = f.read(2)
        if data != b"\xff\xd8":
            raise ValueError("keyframes.jpg is not a JPEG")
        while True:
            marker = f.read(2)
            if len(marker) < 2 or marker[0] != 0xFF:
                raise ValueError("no SOF marker found in keyframes.jpg")
            code = marker[1]
            length = struct.unpack(">H", f.read(2))[0]
            if code in (0xC0, 0xC1, 0xC2):  # SOF0/1/2: baseline/extended/progressive
                f.read(1)  # precision
                height, width = struct.unpack(">HH", f.read(4))
                return width, height
            f.seek(length - 2, 1)


def validate(path):
    """Enforce the gate before anything is handed in."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"missing stills sheet: {path}")
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise ValueError(f"keyframes.jpg is {size} bytes, over the 1 MiB gate")
    width, height = jpeg_size(path)
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        raise ValueError(
            f"keyframes.jpg is {width}x{height}, over the "
            f"{MAX_WIDTH}x{MAX_HEIGHT} gate"
        )
    return size, width, height


def main():
    src = sheet_path()
    size, width, height = validate(src)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, out)
    print(out)
    print(f"keyframes.jpg ({size} bytes, {width}x{height}) -> entry.png")


if __name__ == "__main__":
    main()
