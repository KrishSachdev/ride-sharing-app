import random

import pytest

from data_structures.graph import Graph
from algorithms.pathfinding import (
    approx_distance_m,
    dijkstra,
    dijkstra_multi_goal,
    a_star,
    reconstruct_path,
    find_nearest_brute_force,
    find_nearest_dijkstra_kdtree,
    find_nearest_astar_kdtree,
)

GRID = 12
SPACING = 0.002  # ~222 m between neighbors


@pytest.fixture
def grid_graph():
    """GRID x GRID lattice around San Francisco with metric edge weights."""
    g = Graph()
    for i in range(GRID):
        for j in range(GRID):
            g.add_node((i, j), 37.75 + i * SPACING, -122.45 + j * SPACING)
    for i in range(GRID):
        for j in range(GRID):
            for di, dj in ((1, 0), (0, 1)):
                ni, nj = i + di, j + dj
                if ni < GRID and nj < GRID:
                    w = approx_distance_m(g.nodes[(i, j)], g.nodes[(ni, nj)])
                    g.add_edge((i, j), (ni, nj), w)
    return g


def path_cost(graph, path):
    total = 0.0
    for a, b in zip(path, path[1:]):
        weights = [w for n, w in graph.get_neighbors(a) if n == b]
        assert weights, f"{a} -> {b} is not an edge"
        total += min(weights)
    return total


class TestShortestPaths:
    def test_dijkstra_and_astar_agree(self, grid_graph):
        start, goal = (0, 0), (11, 7)
        d_cost, d_from, _ = dijkstra(grid_graph, start, goal)
        a_cost, a_from, _ = a_star(grid_graph, start, goal)
        assert d_cost[goal] == pytest.approx(a_cost[goal], rel=1e-9)

        d_path = reconstruct_path(d_from, start, goal)
        a_path = reconstruct_path(a_from, start, goal)
        assert path_cost(grid_graph, d_path) == pytest.approx(d_cost[goal], rel=1e-9)
        assert path_cost(grid_graph, a_path) == pytest.approx(a_cost[goal], rel=1e-9)

    def test_astar_expands_no_more_than_dijkstra(self, grid_graph):
        start, goal = (0, 0), (11, 11)
        _, _, d_exp = dijkstra(grid_graph, start, goal)
        _, _, a_exp = a_star(grid_graph, start, goal)
        assert a_exp <= d_exp

    def test_path_endpoints(self, grid_graph):
        start, goal = (2, 3), (9, 1)
        _, came_from, _ = dijkstra(grid_graph, start, goal)
        path = reconstruct_path(came_from, start, goal)
        assert path[0] == start and path[-1] == goal

    def test_unreachable_goal_gives_empty_path(self):
        g = Graph()
        g.add_node(1, 0.0, 0.0)
        g.add_node(2, 0.001, 0.001)  # isolated
        _, came_from, _ = dijkstra(g, 1, 2)
        assert reconstruct_path(came_from, 1, 2) == []

    def test_traffic_changes_route_cost(self, grid_graph):
        start, goal = (0, 0), (0, 3)
        base, _, _ = dijkstra(grid_graph, start, goal)
        base_cost = base[goal]
        for j in range(3):
            grid_graph.set_traffic((0, j), (0, j + 1), 5.0)
        after, _, _ = dijkstra(grid_graph, start, goal)
        assert after[goal] > base_cost  # direct row is now congested


class TestMultiGoalDijkstra:
    def test_finds_closest_goal(self, grid_graph):
        start = (0, 0)
        goals = [(11, 11), (2, 2), (8, 5)]
        found, cost, came_from, _ = dijkstra_multi_goal(grid_graph, start, goals)

        per_goal = {}
        for goal in goals:
            c, _, _ = dijkstra(grid_graph, start, goal)
            per_goal[goal] = c[goal]
        assert found == min(per_goal, key=per_goal.get)
        assert cost[found] == pytest.approx(per_goal[found], rel=1e-9)
        assert reconstruct_path(came_from, start, found)[0] == start

    def test_no_reachable_goal(self):
        g = Graph()
        g.add_node(1, 0.0, 0.0)
        g.add_node(2, 0.001, 0.001)
        found, _, _, _ = dijkstra_multi_goal(g, 1, [2])
        assert found is None


class TestDriverMatching:
    def test_all_algorithms_agree_when_k_covers_all_drivers(self, grid_graph):
        rng = random.Random(1)
        nodes = list(grid_graph.nodes)
        for trial in range(10):
            rider = rng.choice(nodes)
            drivers = rng.sample(nodes, 6)
            bf = find_nearest_brute_force(grid_graph, rider, drivers)
            dk = find_nearest_dijkstra_kdtree(grid_graph, rider, drivers, k=6)
            ak = find_nearest_astar_kdtree(grid_graph, rider, drivers, k=6)
            assert dk['cost'] == pytest.approx(bf['cost'], rel=1e-9)
            assert ak['cost'] == pytest.approx(bf['cost'], rel=1e-9)

    def test_kdtree_variants_agree_with_each_other(self, grid_graph):
        rng = random.Random(2)
        nodes = list(grid_graph.nodes)
        for trial in range(10):
            rider = rng.choice(nodes)
            drivers = rng.sample(nodes, 20)
            dk = find_nearest_dijkstra_kdtree(grid_graph, rider, drivers, k=5)
            ak = find_nearest_astar_kdtree(grid_graph, rider, drivers, k=5)
            assert ak['cost'] == pytest.approx(dk['cost'], rel=1e-9)

    def test_rider_on_driver_node(self, grid_graph):
        rider = (5, 5)
        res = find_nearest_brute_force(grid_graph, rider, [rider, (0, 0)])
        assert res['driver_node'] == rider
        assert res['cost'] == 0.0
        assert res['path'] == [rider]

    def test_result_paths_are_valid(self, grid_graph):
        rng = random.Random(3)
        nodes = list(grid_graph.nodes)
        rider = rng.choice(nodes)
        drivers = rng.sample(nodes, 8)
        for res in (
            find_nearest_brute_force(grid_graph, rider, drivers),
            find_nearest_dijkstra_kdtree(grid_graph, rider, drivers, k=4),
            find_nearest_astar_kdtree(grid_graph, rider, drivers, k=4),
        ):
            path = res['path']
            assert path[0] == rider
            assert path[-1] == res['driver_node']
            assert path_cost(grid_graph, path) == pytest.approx(res['cost'], rel=1e-9)
