"""Guard for the site title and the menus.

The site title, the tagline and the navigation menus are LOCKED (decided
9 Dec 2026). The scripts that can rewrite the menu call blocked() before they
write anything. A dry run is always allowed; a real change needs a person to
set SITE_UNLOCK=yes for that one run. site_lock.json holds what the locked
things should look like, so the weekly audit can report drift.
"""
from __future__ import annotations

import os


def blocked(execute: bool, what: str = "the menu") -> bool:
    """True when a real write to a locked thing should be refused."""
    if not execute:
        return False
    if os.environ.get("SITE_UNLOCK", "").strip().lower() == "yes":
        print(f"SITE_UNLOCK=yes: changing {what} on request.", flush=True)
        return False
    print(
        f"LOCKED: {what} and the site title are locked (see site_lock.json). "
        "Nothing was changed. To change them on purpose, run once with "
        "SITE_UNLOCK=yes.",
        flush=True,
    )
    return True
