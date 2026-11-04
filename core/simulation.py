import random
import math

class MovingDriver:
    BASE_SPEED = 0.0001  # degrees per 50ms tick (~11 m/tick)

    def __init__(self, driver_id, start_node, graph, map_widget):
        self.id = driver_id
        self.current_node = start_node
        self.prev_node = None
        self.graph = graph
        self.map_widget = map_widget
        self.lat, self.lon = graph.nodes[start_node]
        self.path = []
        self.speed = self.BASE_SPEED * random.uniform(0.75, 1.25)
        self.assigned_rider = False
        self.on_arrival = None
        self.marker = None
        self._make_marker(busy=False)

    def _make_marker(self, busy):
        if self.marker:
            self.marker.delete()
        self.marker = self.map_widget.set_marker(
            self.lat, self.lon,
            text=None,
            marker_color_outside="#f59e0b" if busy else "blue",
            marker_color_circle="white",
        )

    def set_busy(self, busy):
        self._make_marker(busy)

    def remove(self):
        if self.marker:
            self.marker.delete()
            self.marker = None

    def assign_ride(self, path_nodes, on_arrival=None):
        self.path = list(path_nodes)
        self.assigned_rider = True
        self.on_arrival = on_arrival
        self.set_busy(True)

    def release(self):
        self.path = []
        self.assigned_rider = False
        self.on_arrival = None
        self.set_busy(False)

    def wander(self):
        curr = self.current_node
        prev = self.prev_node
        for _ in range(8):
            neighbors = self.graph.get_neighbors(curr)
            if not neighbors: break
            # avoid immediately backtracking unless it's a dead end
            choices = [n for n, _ in neighbors if n != prev] or [n for n, _ in neighbors]
            nxt = random.choice(choices)
            self.path.append(nxt)
            prev, curr = curr, nxt

    def update_position(self):
        if not self.path and not self.assigned_rider:
            self.wander()
        if self.path:
            target_node = self.path[0]
            t_lat, t_lon = self.graph.nodes[target_node]
            d_lat = t_lat - self.lat
            d_lon = t_lon - self.lon
            dist = math.hypot(d_lat, d_lon)
            traffic_mult = self.graph.traffic_mults.get((self.current_node, target_node), 1.0)
            adjusted_mult = 1.0 + (traffic_mult - 1.0) * 0.75
            actual_speed = self.speed / adjusted_mult

            if dist <= actual_speed:
                self.lat, self.lon = t_lat, t_lon
                self.prev_node = self.current_node
                self.current_node = target_node
                self.path.pop(0)
                if not self.path and self.assigned_rider:
                    self.assigned_rider = False
                    callback, self.on_arrival = self.on_arrival, None
                    if callback:
                        callback(self)
            else:
                self.lat += (d_lat / dist) * actual_speed
                self.lon += (d_lon / dist) * actual_speed

        if self.marker:
            self.marker.set_position(self.lat, self.lon)
