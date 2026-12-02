"""Immutable finite-state representation for constrained mechanical disassembly."""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet

from actuglyph.domain import World


@dataclass(frozen=True)
class AssemblyState:
    removed_components: FrozenSet[str] = frozenset()
    released_fasteners: FrozenSet[str] = frozenset()
    executed_actions: tuple[str, ...] = ()

    @classmethod
    def from_world(cls, world: World) -> "AssemblyState":
        initial_released = frozenset(f.id for f in world.fasteners if f.released)
        return cls(removed_components=frozenset(), released_fasteners=initial_released, executed_actions=())

    def with_removed(self, component_id: str, action_id: str) -> "AssemblyState":
        return AssemblyState(
            removed_components=self.removed_components | {component_id},
            released_fasteners=self.released_fasteners,
            executed_actions=self.executed_actions + (action_id,),
        )

    def with_released(self, fastener_id: str, action_id: str) -> "AssemblyState":
        return AssemblyState(
            removed_components=self.removed_components,
            released_fasteners=self.released_fasteners | {fastener_id},
            executed_actions=self.executed_actions + (action_id,),
        )

    def with_action_only(self, action_id: str) -> "AssemblyState":
        return AssemblyState(
            removed_components=self.removed_components,
            released_fasteners=self.released_fasteners,
            executed_actions=self.executed_actions + (action_id,),
        )

    def state_key(self) -> tuple[FrozenSet[str], FrozenSet[str]]:
        return (self.removed_components, self.released_fasteners)
