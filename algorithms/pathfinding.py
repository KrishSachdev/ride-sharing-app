import math
import time
from data_structures.priority_queue import PriorityQueue
from data_structures.kd_tree import KDTree

METERS_PER_DEG = 111320.0

def approx_distance_m(p, q):
    """Equirectangular approximation of the distance in meters between two (lat, lon) points."""
    lat1, lon1 = p
    lat2, lon2 = q
    mean_lat = math.radians((lat1 + lat2) / 2)
    dy = (lat1 - lat2) * METERS_PER_DEG
    dx = (lon1 - lon2) * METERS_PER_DEG * math.cos(mean_lat)
    return math.hypot(dx, dy)

def heuristic_euclidean(graph, a, b):
    # Straight-line distance in meters; never exceeds road distance, so A* stays admissible.
    return approx_distance_m(graph.nodes[a], graph.nodes[b])

def dijkstra(graph, start, goal=None):
    pq = PriorityQueue()
    pq.put(start, 0.0)
    cost = {start: 0.0}
    came_from = {start: None}
    visited = set()
    expanded = 0

    while not pq.empty():
        current = pq.get()
        if current in visited:
            continue  # stale heap entry
        visited.add(current)
        expanded += 1
        if goal is not None and current == goal: break

        for neighbor, weight in graph.get_neighbors(current):
            new_cost = cost[current] + weight
            if neighbor not in cost or new_cost < cost[neighbor]:
                cost[neighbor] = new_cost
                came_from[neighbor] = current
                pq.put(neighbor, new_cost)
    return cost, came_from, expanded

def dijkstra_multi_goal(graph, start, goals):
    """Single Dijkstra sweep that stops at the first goal it settles.

    Dijkstra settles nodes in nondecreasing cost order, so the first goal
    settled is the closest goal by road distance — one sweep replaces one
    full run per goal.
    """
    goal_set = set(goals)
    pq = PriorityQueue()
    pq.put(start, 0.0)
    cost = {start: 0.0}
    came_from = {start: None}
    visited = set()
    expanded = 0
    found = None

    while not pq.empty():
        current = pq.get()
        if current in visited:
            continue  # stale heap entry
        visited.add(current)
        expanded += 1
        if current in goal_set:
            found = current
            break

        for neighbor, weight in graph.get_neighbors(current):
            new_cost = cost[current] + weight
            if neighbor not in cost or new_cost < cost[neighbor]:
                cost[neighbor] = new_cost
                came_from[neighbor] = current
                pq.put(neighbor, new_cost)
    return found, cost, came_from, expanded

def a_star(graph, start, goal):
    pq = PriorityQueue()
    pq.put(start, 0.0)
    g_score = {start: 0.0}
    came_from = {start: None}
    closed = set()
    expanded = 0

    while not pq.empty():
        current = pq.get()
        if current in closed:
            continue  # stale heap entry
        closed.add(current)
        expanded += 1
        if current == goal: break

        for neighbor, weight in graph.get_neighbors(current):
            tent_g = g_score[current] + weight
            if neighbor not in g_score or tent_g < g_score[neighbor]:
                g_score[neighbor] = tent_g
                f_score = tent_g + heuristic_euclidean(graph, neighbor, goal)
                came_from[neighbor] = current
                pq.put(neighbor, f_score)
    return g_score, came_from, expanded

def reconstruct_path(came_from, start, goal):
    if goal not in came_from: return []
    path = []
    current = goal
    while current is not None:
        path.append(current)
        current = came_from.get(current)
    path.reverse()
    return path if (path and path[0] == start) else []

def find_nearest_brute_force(graph, rider_node, driver_nodes):
    t0 = time.perf_counter()
    cost_map, came_from, exp = dijkstra(graph, rider_node, None)

    best_driver = None
    best_cost = float('inf')
    for dn in driver_nodes:
        if dn in cost_map and cost_map[dn] < best_cost:
            best_cost = cost_map[dn]
            best_driver = dn

    path = reconstruct_path(came_from, rider_node, best_driver) if best_driver else []
    elapsed = (time.perf_counter() - t0) * 1000
    return {'driver_node': best_driver, 'cost': best_cost, 'path': path, 'expanded': exp, 'elapsed_ms': elapsed, 'algorithm': 'Brute Force'}

def _kd_candidates(graph, rider_node, driver_nodes, k):
    """K nearest driver nodes by straight-line distance, nearest first.

    Coordinates are projected to (lat, lon * cos(lat)) before building the
    tree — a longitude degree is shorter than a latitude degree away from
    the equator, and skipping the correction skews candidate picks.
    """
    rider_pt = graph.nodes[rider_node]
    cos_lat = math.cos(math.radians(rider_pt[0]))
    pts = []
    for dn in driver_nodes:
        lat, lon = graph.nodes[dn]
        pts.append(((lat, lon * cos_lat), dn))
    tree = KDTree(pts)
    cands = tree.nearest_neighbor((rider_pt[0], rider_pt[1] * cos_lat), k=k)
    return list(dict.fromkeys(cands))  # dedupe (several drivers can share a node), keep order

def find_nearest_dijkstra_kdtree(graph, rider_node, driver_nodes, k=8):
    t0 = time.perf_counter()
    cands = _kd_candidates(graph, rider_node, driver_nodes, k)

    # One multi-goal sweep: the first candidate settled is the closest by
    # road distance, so k separate runs collapse into one.
    best_driver, cost_map, came_from, expanded = dijkstra_multi_goal(graph, rider_node, cands)
    best_cost = cost_map[best_driver] if best_driver is not None else float('inf')
    best_path = reconstruct_path(came_from, rider_node, best_driver) if best_driver is not None else []

    elapsed = (time.perf_counter() - t0) * 1000
    return {'driver_node': best_driver, 'cost': best_cost, 'path': best_path, 'expanded': expanded, 'elapsed_ms': elapsed, 'algorithm': 'Dijkstra + KD-Tree'}

def find_nearest_astar_kdtree(graph, rider_node, driver_nodes, k=8):
    t0 = time.perf_counter()
    cands = _kd_candidates(graph, rider_node, driver_nodes, k)

    best_cost = float('inf')
    best_path = []
    best_driver = None
    total_exp = 0

    for cand in cands:
        # Straight-line distance never exceeds road distance, so a candidate
        # whose lower bound already reaches best_cost can't win.
        if heuristic_euclidean(graph, rider_node, cand) >= best_cost:
            continue
        c_map, cf, exp = a_star(graph, rider_node, cand)
        total_exp += exp
        if cand in c_map and c_map[cand] < best_cost:
            best_cost = c_map[cand]
            best_path = reconstruct_path(cf, rider_node, cand)
            best_driver = cand

    elapsed = (time.perf_counter() - t0) * 1000
    return {'driver_node': best_driver, 'cost': best_cost, 'path': best_path, 'expanded': total_exp, 'elapsed_ms': elapsed, 'algorithm': 'A* + KD-Tree'}
