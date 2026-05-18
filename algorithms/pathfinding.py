import math
import time
from data_structures.priority_queue import PriorityQueue
from data_structures.kd_tree import KDTree

def heuristic_euclidean(graph, a, b):
    ax, ay = graph.nodes[a]
    bx, by = graph.nodes[b]
    # Multiply by ~111,000 to convert degrees to approx meters
    return math.hypot(ax - bx, ay - by) * 111000

def dijkstra(graph, start, goal=None):
    pq = PriorityQueue()
    pq.put(start, 0)
    cost = {start: 0}
    came_from = {start: None}
    expanded = 0

    while not pq.empty():
        current = pq.get()
        expanded += 1
        if goal is not None and current == goal: break
        
        for neighbor, weight in graph.get_neighbors(current):
            new_cost = cost[current] + weight
            if neighbor not in cost or new_cost < cost[neighbor]:
                cost[neighbor] = new_cost
                came_from[neighbor] = current
                pq.put(neighbor, new_cost)
    return cost, came_from, expanded

def a_star(graph, start, goal):
    pq = PriorityQueue()
    pq.put(start, 0)
    g_score = {start: 0}
    came_from = {start: None}
    expanded = 0

    while not pq.empty():
        current = pq.get()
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
    elapsed = (time.perf_counter() - t0) * 1000
    
    best_driver = None
    best_cost = float('inf')
    for dn in driver_nodes:
        if dn in cost_map and cost_map[dn] < best_cost:
            best_cost = cost_map[dn]
            best_driver = dn
            
    path = reconstruct_path(came_from, rider_node, best_driver) if best_driver else []
    return {'driver_node': best_driver, 'cost': best_cost, 'path': path, 'expanded': exp, 'elapsed_ms': elapsed, 'algorithm': 'Brute Force'}

def find_nearest_dijkstra_kdtree(graph, rider_node, driver_nodes, tree=None, k=8):
    t0 = time.perf_counter()
    if not tree:
        pts = [(graph.nodes[dn], dn) for dn in driver_nodes]
        tree = KDTree(pts)
    
    rider_pt = graph.nodes[rider_node]
    cands = tree.nearest_neighbor(rider_pt, k=k)
    
    best_cost = float('inf')
    best_path = []
    best_driver = None
    total_exp = 0
    
    for cand in cands:
        c_map, cf, exp = dijkstra(graph, rider_node, goal=cand)
        total_exp += exp
        if cand in c_map and c_map[cand] < best_cost:
            best_cost = c_map[cand]
            best_path = reconstruct_path(cf, rider_node, cand)
            best_driver = cand
            
    elapsed = (time.perf_counter() - t0) * 1000
    return {'driver_node': best_driver, 'cost': best_cost, 'path': best_path, 'expanded': total_exp, 'elapsed_ms': elapsed, 'algorithm': 'Dijkstra + KD-Tree'}

def find_nearest_astar_kdtree(graph, rider_node, driver_nodes, tree=None, k=8):
    t0 = time.perf_counter()
    if not tree:
        pts = [(graph.nodes[dn], dn) for dn in driver_nodes]
        tree = KDTree(pts)
    
    rider_pt = graph.nodes[rider_node]
    cands = tree.nearest_neighbor(rider_pt, k=k)
    
    best_cost = float('inf')
    best_path = []
    best_driver = None
    total_exp = 0
    
    for cand in cands:
        c_map, cf, exp = a_star(graph, rider_node, cand)
        total_exp += exp
        if cand in c_map and c_map[cand] < best_cost:
            best_cost = c_map[cand]
            best_path = reconstruct_path(cf, rider_node, cand)
            best_driver = cand
            
    elapsed = (time.perf_counter() - t0) * 1000
    return {'driver_node': best_driver, 'cost': best_cost, 'path': best_path, 'expanded': total_exp, 'elapsed_ms': elapsed, 'algorithm': 'A* + KD-Tree'}
