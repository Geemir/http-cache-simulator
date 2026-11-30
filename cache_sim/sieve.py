"""SIEVE's eviction hand with optional delayed admission for large objects."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass


@dataclass(slots=True, eq=False)
class _Node:
    key: str
    newer: _Node | None = None
    older: _Node | None = None
    visited: bool = False


class Sieve:
    def __init__(self, capacity_bytes: int, *, gated: bool):
        self.threshold = capacity_bytes // 4 if gated else capacity_bytes
        self.ghost: OrderedDict[str, None] = OrderedDict()
        self.nodes: dict[str, _Node] = {}
        self.oldest: _Node | None = None
        self.newest: _Node | None = None
        self.hand: _Node | None = None

    def admit(self, key: str, size: int) -> bool:
        if size <= self.threshold:
            return True
        if key in self.ghost:
            del self.ghost[key]
            return True
        self.ghost[key] = None
        if len(self.ghost) > 64:
            self.ghost.popitem(last=False)
        return False

    def hit(self, key: str) -> None:
        self.nodes[key].visited = True

    def insert(self, key: str) -> None:
        node = _Node(key, older=self.newest)
        if self.newest is None:
            self.oldest = node
        else:
            self.newest.newer = node
        self.newest = node
        self.nodes[key] = node

    def evict(self) -> str:
        node = self.hand or self.oldest
        assert node is not None
        while node.visited:
            node.visited = False
            node = node.newer or self.oldest
            assert node is not None
        self.hand = node.newer
        if node.older is None:
            self.oldest = node.newer
        else:
            node.older.newer = node.newer
        if node.newer is None:
            self.newest = node.older
        else:
            node.newer.older = node.older
        del self.nodes[node.key]
        return node.key
