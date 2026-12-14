import heapq
import math

# (dx, dy, cost): 4 straight moves cost 1, 4 diagonal moves cost about 1.414
NEIGHBORS = [
    (1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
    (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)),
    (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2)),
]


def heuristic(a, b):
    """Octile distance: the exact shortest distance on an 8-direction grid with no walls.
    It never overestimates, so A* is guaranteed to find the shortest path."""
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return (dx + dy) + (math.sqrt(2) - 2) * min(dx, dy)


def astar(tilemap, start, goal):
    """Find the shortest path of tiles from start to goal.
    Returns a list of (col, row) tiles, not including start. Empty list if no path."""

    if start == goal or not tilemap.is_walkable(*goal):
        return []

    open_heap = [(0, start)]           # tiles to explore, ordered by f = g + h
    came_from = {start: None}          # how we reached each tile
    g_cost = {start: 0}                # cheapest known cost from start

    while open_heap:
        _, current = heapq.heappop(open_heap)

        if current == goal:
            break

        for dx, dy, step_cost in NEIGHBORS:
            nxt = (current[0] + dx, current[1] + dy)

            if not tilemap.is_walkable(*nxt):
                continue

            # No cutting corners: a diagonal move needs both side tiles open
            if dx != 0 and dy != 0:
                if not tilemap.is_walkable(current[0] + dx, current[1]):
                    continue
                if not tilemap.is_walkable(current[0], current[1] + dy):
                    continue

            new_cost = g_cost[current] + step_cost
            if nxt not in g_cost or new_cost < g_cost[nxt]:
                g_cost[nxt] = new_cost
                came_from[nxt] = current
                priority = new_cost + heuristic(nxt, goal)
                heapq.heappush(open_heap, (priority, nxt))

    if goal not in came_from:
        return []

    # Walk backward from goal to start to build the path
    path = []
    node = goal
    while node != start:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path