"""Optimized finite-state disassembly planner using parent pointers, deque BFS, heapq Dijkstra, and Kahn topological sort."""

from __future__ import annotations

import heapq
import time
from collections import deque
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from actuglyph.actions import AssemblyState, MotionChecker, step_action
from actuglyph.domain import PlanReplayStatus, PlanSearchStats, SolverDecision, World


@dataclass(frozen=True)
class PlanResult:
    decision: SolverDecision
    optimal_plan: Tuple[str, ...]
    total_cost: float
    all_minimal_plans: Tuple[Tuple[str, ...], ...]
    nodes_explored: int
    goal_reached: bool
    stats: PlanSearchStats
    reason: str = ""


def topological_dependency_order(world: World) -> Tuple[bool, Tuple[str, ...], str]:
    """Kahn's algorithm for dependency-only action graphs (detects cycles in O(V+E))."""
    nodes = [a.id for a in world.allowed_actions]
    in_deg: Dict[str, int] = {nid: 0 for nid in nodes}
    adj: Dict[str, List[str]] = {nid: [] for nid in nodes}

    # Map fastener/component producers to actions that release/remove them
    fastener_releaser = {a.fastener_id: a.id for a in world.allowed_actions if a.fastener_id}
    comp_remover = {a.component_id: a.id for a in world.allowed_actions if a.component_id and a.id != world.goal_action_id}

    for a in world.allowed_actions:
        for fid in a.precondition.required_released_fasteners:
            src = fastener_releaser.get(fid)
            if src and src != a.id:
                adj[src].append(a.id)
                in_deg[a.id] += 1
        for cid in a.precondition.required_removed_components:
            src = comp_remover.get(cid)
            if src and src != a.id:
                adj[src].append(a.id)
                in_deg[a.id] += 1

    q = deque(sorted(n for n, d in in_deg.items() if d == 0))
    order: List[str] = []
    while q:
        u = q.popleft()
        order.append(u)
        for v in adj[u]:
            in_deg[v] -= 1
            if in_deg[v] == 0:
                q.append(v)

    if len(order) != len(nodes):
        return (False, (), "Cycle detected in action precondition graph")
    return (True, tuple(order), "Acyclic topological order computed")


def _reconstruct_plan(parent: Dict[int, Tuple[int, str]], node_id: int, last_action: str) -> Tuple[str, ...]:
    seq = [last_action]
    cur = node_id
    while cur in parent:
        prev_id, act_id = parent[cur]
        seq.append(act_id)
        cur = prev_id
    seq.reverse()
    return tuple(seq)


def _is_goal(world: World, state: AssemblyState, last_action: str, goal_action_id: Optional[str]) -> bool:
    if goal_action_id and last_action == goal_action_id:
        return True
    if world.goal_component_id and world.goal_component_id in state.removed_components:
        return True
    return False


def plan_disassembly(
    world: World,
    goal_action_id: Optional[str] = None,
    motion_checker: Optional[MotionChecker] = None,
    max_nodes: int = 5000,
    max_depth: int = 12,
    max_minimal_plans: int = 8,
) -> PlanResult:
    """Shortest valid action sequence using parent-pointer BFS (unit cost) or Dijkstra (weighted)."""
    t0 = time.perf_counter()
    target_action = goal_action_id or world.goal_action_id
    start = AssemblyState.from_world(world)

    if world.goal_component_id and world.goal_component_id in start.removed_components:
        stats = PlanSearchStats(expanded_states=0, visited_states=1, termination_reason="initial_goal", elapsed_time_ms=0.0)
        return PlanResult(SolverDecision.FEASIBLE, (), 0.0, ((),), 1, True, stats, "Goal already satisfied")

    costs = {a.cost for a in world.allowed_actions}
    uniform_cost = len(costs) <= 1

    # Parent pointers indexed by compact integer node IDs (avoids copying path tuples into frontier)
    parent: Dict[int, Tuple[int, str]] = {}
    depth_of: Dict[int, int] = {0: 0}
    next_id = 1

    best_goal_cost: Optional[float] = None
    minimal_plans: List[Tuple[str, ...]] = []
    expanded = 0
    edges = 0
    peak_frontier = 1
    best_cost_by_key: Dict[tuple, float] = {start.state_key(): 0.0}

    if uniform_cost:
        unit = next(iter(costs)) if costs else 1.0
        queue: deque[Tuple[int, AssemblyState, float]] = deque([(0, start, 0.0)])

        while queue:
            peak_frontier = max(peak_frontier, len(queue))
            nid, state, g_cost = queue.popleft()
            if best_goal_cost is not None and g_cost > best_goal_cost + 1e-9:
                continue
            expanded += 1
            if expanded > max_nodes:
                if minimal_plans:
                    break
                stats = PlanSearchStats(
                    expanded_states=expanded,
                    generated_edges=edges,
                    peak_frontier=peak_frontier,
                    visited_states=len(best_cost_by_key),
                    termination_reason="node_limit_reached",
                    elapsed_time_ms=round((time.perf_counter() - t0) * 1000.0, 3),
                )
                return PlanResult(SolverDecision.UNKNOWN, (), float("inf"), (), expanded, False, stats, f"Node limit ({max_nodes}) reached")

            if depth_of[nid] >= max_depth:
                continue

            for action in world.allowed_actions:
                edges += 1
                res = step_action(world, state, action.id, motion_checker=motion_checker)
                if res.status != PlanReplayStatus.VALID_PLAN or res.next_state is None:
                    continue
                nxt = res.next_state
                n_cost = g_cost + unit

                if _is_goal(world, nxt, action.id, target_action):
                    plan = _reconstruct_plan(parent, nid, action.id)
                    if best_goal_cost is None or n_cost < best_goal_cost - 1e-9:
                        best_goal_cost = n_cost
                        minimal_plans = [plan]
                    elif abs(n_cost - best_goal_cost) <= 1e-9 and len(minimal_plans) < max_minimal_plans:
                        if plan not in minimal_plans:
                            minimal_plans.append(plan)
                    continue

                if best_goal_cost is not None and n_cost >= best_goal_cost - 1e-9:
                    continue

                key = nxt.state_key()
                prev = best_cost_by_key.get(key)
                if prev is None or n_cost < prev + 1e-9:
                    best_cost_by_key[key] = min(n_cost, prev) if prev is not None else n_cost
                    child_id = next_id
                    next_id += 1
                    parent[child_id] = (nid, action.id)
                    depth_of[child_id] = depth_of[nid] + 1
                    # Store lightweight state without path history copy
                    lite = AssemblyState(nxt.removed_components, nxt.released_fasteners, ())
                    queue.append((child_id, lite, n_cost))
    else:
        heap: List[Tuple[float, int, AssemblyState]] = [(0.0, 0, start)]
        while heap:
            peak_frontier = max(peak_frontier, len(heap))
            g_cost, nid, state = heapq.heappop(heap)
            if best_goal_cost is not None and g_cost > best_goal_cost + 1e-9:
                break
            expanded += 1
            if expanded > max_nodes:
                if minimal_plans:
                    break
                stats = PlanSearchStats(
                    expanded_states=expanded,
                    generated_edges=edges,
                    peak_frontier=peak_frontier,
                    visited_states=len(best_cost_by_key),
                    termination_reason="node_limit_reached",
                    elapsed_time_ms=round((time.perf_counter() - t0) * 1000.0, 3),
                )
                return PlanResult(SolverDecision.UNKNOWN, (), float("inf"), (), expanded, False, stats, f"Node limit ({max_nodes}) reached")

            if depth_of[nid] >= max_depth:
                continue

            for action in world.allowed_actions:
                edges += 1
                res = step_action(world, state, action.id, motion_checker=motion_checker)
                if res.status != PlanReplayStatus.VALID_PLAN or res.next_state is None:
                    continue
                nxt = res.next_state
                n_cost = g_cost + res.cost

                if _is_goal(world, nxt, action.id, target_action):
                    plan = _reconstruct_plan(parent, nid, action.id)
                    if best_goal_cost is None or n_cost < best_goal_cost - 1e-9:
                        best_goal_cost = n_cost
                        minimal_plans = [plan]
                    elif abs(n_cost - best_goal_cost) <= 1e-9 and len(minimal_plans) < max_minimal_plans:
                        if plan not in minimal_plans:
                            minimal_plans.append(plan)
                    continue

                if best_goal_cost is not None and n_cost >= best_goal_cost - 1e-9:
                    continue

                key = nxt.state_key()
                prev = best_cost_by_key.get(key)
                if prev is None or n_cost <= prev + 1e-9:
                    best_cost_by_key[key] = min(n_cost, prev) if prev is not None else n_cost
                    child_id = next_id
                    next_id += 1
                    parent[child_id] = (nid, action.id)
                    depth_of[child_id] = depth_of[nid] + 1
                    lite = AssemblyState(nxt.removed_components, nxt.released_fasteners, ())
                    heapq.heappush(heap, (n_cost, child_id, lite))

    elapsed = round((time.perf_counter() - t0) * 1000.0, 3)
    if minimal_plans and best_goal_cost is not None:
        stats = PlanSearchStats(
            expanded_states=expanded,
            generated_edges=edges,
            peak_frontier=peak_frontier,
            visited_states=len(best_cost_by_key),
            termination_reason="optimal_found",
            elapsed_time_ms=elapsed,
        )
        return PlanResult(
            SolverDecision.FEASIBLE,
            minimal_plans[0],
            round(best_goal_cost, 6),
            tuple(minimal_plans),
            expanded,
            True,
            stats,
            f"Found {len(minimal_plans)} minimal-cost plan(s) with cost {best_goal_cost:.2f}",
        )

    stats = PlanSearchStats(
        expanded_states=expanded,
        generated_edges=edges,
        peak_frontier=peak_frontier,
        visited_states=len(best_cost_by_key),
        termination_reason="exhausted_unreachable",
        elapsed_time_ms=elapsed,
    )
    return PlanResult(SolverDecision.BLOCKED, (), float("inf"), (), expanded, False, stats, "Goal unreachable in finite action space")
