import math
import random

from data_structures.graph import Graph
from data_structures.priority_queue import PriorityQueue
from data_structures.kd_tree import KDTree


class TestPriorityQueue:
    def test_orders_by_priority(self):
        pq = PriorityQueue()
        pq.put("c", 3)
        pq.put("a", 1)
        pq.put("b", 2)
        assert [pq.get() for _ in range(3)] == ["a", "b", "c"]

    def test_ties_are_fifo(self):
        pq = PriorityQueue()
        for item in ["first", "second", "third"]:
            pq.put(item, 1.0)
        assert [pq.get() for _ in range(3)] == ["first", "second", "third"]

    def test_uncomparable_items_never_compared(self):
        pq = PriorityQueue()
        pq.put({"a": 1}, 2.0)
        pq.put({"b": 2}, 2.0)  # dicts aren't orderable; counter must break the tie
        assert pq.get() == {"a": 1}

    def test_empty(self):
        pq = PriorityQueue()
        assert pq.empty()
        pq.put("x", 0)
        assert not pq.empty()


class TestGraph:
    def test_add_edge_is_bidirectional(self):
        g = Graph()
        g.add_node(1, 0.0, 0.0)
        g.add_node(2, 0.0, 1.0)
        g.add_edge(1, 2, 5.0)
        assert (2, 5.0) in g.get_neighbors(1)
        assert (1, 5.0) in g.get_neighbors(2)

    def test_self_loops_ignored(self):
        g = Graph()
        g.add_node(1, 0.0, 0.0)
        g.add_edge(1, 1, 5.0)
        assert g.get_neighbors(1) == []
        assert g.num_edges() == 0

    def test_traffic_multiplier_scales_weight(self):
        g = Graph()
        g.add_node(1, 0.0, 0.0)
        g.add_node(2, 0.0, 1.0)
        g.add_edge(1, 2, 10.0)
        g.set_traffic(1, 2, 3.0)
        assert g.get_neighbors(1) == [(2, 30.0)]
        assert g.get_neighbors(2) == [(1, 30.0)]

    def test_reset_traffic(self):
        g = Graph()
        g.add_node(1, 0.0, 0.0)
        g.add_node(2, 0.0, 1.0)
        g.add_edge(1, 2, 10.0)
        g.set_traffic(1, 2, 4.0)
        g.reset_traffic()
        assert g.get_neighbors(1) == [(2, 10.0)]


class TestKDTree:
    def test_knn_matches_brute_force(self):
        rng = random.Random(42)
        points = [((rng.uniform(0, 10), rng.uniform(0, 10)), f"p{i}") for i in range(200)]
        tree = KDTree(points)
        target = (5.0, 5.0)

        def dist(pt):
            return math.hypot(pt[0] - target[0], pt[1] - target[1])

        for k in (1, 3, 10):
            expected = [d for _, d in sorted(points, key=lambda p: dist(p[0]))][:k]
            got = tree.nearest_neighbor(target, k=k)
            assert sorted(got) == sorted(expected)

    def test_results_ordered_nearest_first(self):
        rng = random.Random(7)
        points = [((rng.uniform(0, 10), rng.uniform(0, 10)), i) for i in range(50)]
        tree = KDTree(points)
        target = (3.0, 3.0)
        got = tree.nearest_neighbor(target, k=8)
        coords = {i: pt for pt, i in points}
        dists = [math.hypot(coords[i][0] - target[0], coords[i][1] - target[1]) for i in got]
        assert dists == sorted(dists)

    def test_k_larger_than_point_count(self):
        points = [((0.0, 0.0), "a"), ((1.0, 1.0), "b")]
        tree = KDTree(points)
        assert sorted(tree.nearest_neighbor((0.0, 0.0), k=10)) == ["a", "b"]

    def test_empty_tree(self):
        tree = KDTree([])
        assert tree.nearest_neighbor((0.0, 0.0), k=3) == []
