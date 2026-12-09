#!/usr/bin/env python3
"""Tests for image_dupes: same photo found at any size, different photos kept apart."""

import io
import random

from PIL import Image, ImageDraw

import image_dupes as d


def photo(seed: int, size=(640, 360)) -> Image.Image:
    """A repeatable pseudo-photograph: blurred random blobs."""
    rnd = random.Random(seed)
    im = Image.new("RGB", size, (rnd.randrange(256),) * 3)
    dr = ImageDraw.Draw(im)
    for _ in range(40):
        x, y = rnd.randrange(size[0]), rnd.randrange(size[1])
        r = rnd.randrange(20, 120)
        c = tuple(rnd.randrange(256) for _ in range(3))
        dr.ellipse((x - r, y - r, x + r, y + r), fill=c)
    return im


def encode(im: Image.Image, fmt="JPEG", **kw) -> bytes:
    buf = io.BytesIO()
    im.save(buf, fmt, **kw)
    return buf.getvalue()


def test_same_photo_at_other_sizes_and_formats_is_near():
    base = photo(1)
    h0 = d.dhash(encode(base, "JPEG", quality=92))
    h1 = d.dhash(encode(base.resize((1280, 720)), "PNG"))
    h2 = d.dhash(encode(base.resize((300, 169)), "JPEG", quality=60))
    assert h0 is not None and h1 is not None and h2 is not None
    assert d.distance(h0, h1) <= d.NEAR_BITS
    assert d.distance(h0, h2) <= d.NEAR_BITS


def test_different_photos_are_not_near():
    hs = [d.dhash(encode(photo(s))) for s in (1, 2, 3, 4, 5)]
    for i in range(len(hs)):
        for j in range(i + 1, len(hs)):
            assert d.distance(hs[i], hs[j]) > d.NEAR_BITS, (i, j)


def test_group_duplicates_keeps_first_as_the_one_to_leave():
    a, b = d.dhash(encode(photo(1))), d.dhash(encode(photo(2)))
    a_again = d.dhash(encode(photo(1).resize((900, 506)), "PNG"))
    groups = d.group_duplicates([("p1", a), ("p2", b), ("p3", a_again), ("p4", a)])
    assert groups == [["p1", "p3", "p4"]]


def test_bad_bytes_give_no_hash():
    assert d.dhash(b"not an image") is None


def test_own_graphics_are_skipped():
    assert d.is_own_graphic("https://x/uploads/a-cover-light.png")
    assert d.is_own_graphic("https://x/uploads/a-infographic.png")
    assert not d.is_own_graphic("https://x/uploads/valve-selection-guide.jpg")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
