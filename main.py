#!/usr/bin/env python3
"""I Swear on the Tuna.

Entry for make.fun's "The Cat Clearly Did Not Knock Over That Mug":
a chubby orange cat sits bolt upright on a kitchen table, one paw
raised like swearing an oath, the other pressed to its chest, huge
innocent eyes on the viewer — while a teal mug lies toppled beside
it, coffee pooled across the wood, one wet paw print in the spill.

The harness gate wants /output/entry.png to be a whole PNG or JPEG,
exactly 1024 by 1024 pixels, at most 1 MiB. The picture ships next
to this file as picture.jpg (JPEG, quality 90). This program, pure
standard library, validates the JPEG before writing it out: SOI and
EOI markers, the frame size from the SOF segment, and the byte cap.
It writes straight to the destination file and chmods it 0644, so
the grader (a different user) can always read the result.
"""

import os
import struct
import sys

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576  # 1 MiB gate cap
SOURCE_NAME = "picture.jpg"
OUTPUT_PATH = "/output/entry.png"

# Start-of-frame markers that carry the image dimensions (all SOFn
# except DHT 0xC4, JPG 0xC8 and DAC 0xCC).
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
}


def fail(message):
    """Abort with a clear reason; a bad picture must never ship."""
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def jpeg_dimensions(data):
    """Return (width, height) parsed from the JPEG SOF segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        fail("picture.jpg does not start with the JPEG SOI marker")
    if data[-2] != 0xFF or data[-1] != 0xD9:
        fail("picture.jpg does not end with the JPEG EOI marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            fail(f"corrupt JPEG: expected marker at byte {pos}")
        marker = data[pos + 1]
        if marker in SOF_MARKERS:
            # Segment: length(2) precision(1) height(2) width(2).
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no SOF seen, give up
            break
        segment_length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if segment_length < 2:
            fail("corrupt JPEG: segment length below 2")
        pos += 2 + segment_length
    fail("no JPEG start-of-frame segment found")


def load_picture():
    """Read and gate-check the shipped picture, returning its bytes."""
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, SOURCE_NAME)
    with open(source, "rb") as handle:
        data = handle.read()
    if len(data) > MAX_BYTES:
        fail(f"picture.jpg is {len(data)} bytes, over the 1 MiB cap")
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail(f"picture.jpg is {width}x{height}, gate wants 1024x1024")
    return data


def write_output(data):
    """Write the picture to /output/entry.png, readable by anyone.

    The grader runs as a different user (65534), so the file is
    written directly at its destination — no temporary file with
    restrictive 0600 permissions — and chmodded 0644 before exit.
    """
    output_dir = os.path.dirname(OUTPUT_PATH)
    os.makedirs(output_dir, exist_ok=True)
    with open(OUTPUT_PATH, "wb") as handle:
        handle.write(data)
    os.chmod(OUTPUT_PATH, 0o644)
    return OUTPUT_PATH


def main():
    """Validate the shipped picture and emit it for the judge."""
    data = load_picture()
    path = write_output(data)
    print(
        f"wrote {path}: {len(data)} bytes, "
        f"{EXPECTED_WIDTH}x{EXPECTED_HEIGHT} JPEG, mode 0644"
    )
    return 0


if __name__ == "__main__":
    main()
