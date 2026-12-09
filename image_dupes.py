"""Spot one photograph used as the featured image of several posts.

The image audit judges whether a picture fits its article. A cutaway hydrogen
tank fits every hydrogen-policy article, so four posts carried it (9 Dec 2026)
and nothing flagged it: each post had its own media id for the same file, so
an id comparison saw four different images.

This compares what the pictures look like. A 64-bit difference hash survives
resizing, recompression and a PNG/JPEG conversion; two files whose hashes
differ in a handful of bits are the same photograph.

Only photographs are compared. Our own cover cards and infographics share a
layout and differ only in text, so a coarse hash would call them duplicates.
"""

from __future__ import annotations

import io
from typing import Iterable

from PIL import Image

HASH_SIZE = 8
NEAR_BITS = 6   # of 64: same picture. Unrelated photographs differ by ~30.


def is_own_graphic(url: str) -> bool:
    """Cover cards and infographics are unique by construction; skip them."""
    u = (url or "").lower()
    return any(k in u for k in ("-cover", "infographic", "logo"))


def dhash(data: bytes) -> int | None:
    try:
        im = Image.open(io.BytesIO(data)).convert("L").resize(
            (HASH_SIZE + 1, HASH_SIZE), Image.LANCZOS)
    except Exception:
        return None
    px = list(im.getdata())
    bits = 0
    for row in range(HASH_SIZE):
        base = row * (HASH_SIZE + 1)
        for col in range(HASH_SIZE):
            bits = (bits << 1) | (1 if px[base + col] > px[base + col + 1] else 0)
    return bits


def distance(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def is_near(h: int, others: Iterable[int]) -> bool:
    return any(distance(h, o) <= NEAR_BITS for o in others)


def group_duplicates(items: list[tuple[object, int]]) -> list[list]:
    """Group keys whose hashes are near each other; return groups of 2 or more.

    items is (key, hash) in keep-first order, so the first key in a group is
    the one to leave alone and the rest are the repeats.
    """
    groups: list[tuple[int, list]] = []
    for key, h in items:
        for rep, members in groups:
            if distance(h, rep) <= NEAR_BITS:
                members.append(key)
                break
        else:
            groups.append((h, [key]))
    return [members for _, members in groups if len(members) > 1]
