"""Seed-separated deterministic random streams for WorldForge."""

from __future__ import annotations

import hashlib
import random


class SeedStreams:
    def __init__(self, master_seed: int) -> None:
        self.master_seed = int(master_seed)

    def stream(self, name: str, sub_id: int = 0) -> random.Random:
        digest = hashlib.sha256(f"{self.master_seed}:{name}:{sub_id}".encode("utf-8")).digest()
        return random.Random(int.from_bytes(digest[:8], "big"))

    @property
    def geometry(self) -> random.Random:
        return self.stream("geometry")

    @property
    def identity(self) -> random.Random:
        return self.stream("identity")

    @property
    def appearance(self) -> random.Random:
        return self.stream("appearance")

    @property
    def camera(self) -> random.Random:
        return self.stream("camera")

    @property
    def options(self) -> random.Random:
        return self.stream("options")

    @property
    def split(self) -> random.Random:
        return self.stream("split")
