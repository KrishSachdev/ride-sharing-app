import random
import math

class MovingDriver:
    def __init__(self, driver_id, start_node, graph, map_widget):
        self.id = driver_id
        self.current_node = start_node
        self.next_node = start_node
        self.graph = graph
        self.map_widget = map_widget
        self.lat = graph.nodes[start_node][0]
        self.lon = graph.nodes[start_node][1]
        self.path = []
        self.speed = 0.00015
        self.assigned_rider = False
        
        self.marker = self.map_widget.set_marker(
            self.lat, self.lon, 
            text=None,
            marker_color_outside="blue", 
            marker_color_circle="white"
        )

    def wander(self):
        if not self.path:
            curr = self.current_node
            for _ in range(8):
                neighbors = self.graph.get_neighbors(curr)
                if not neighbors: break
                nxt = random.choice(neighbors)[0]
                self.path.append(nxt)
                curr = nxt

    def update_position(self):
        if not self.path and not self.assigned_rider:
            self.wander()
        if not self.path:
            pass # stationary at path end
        else:
            target_node = self.path[0]
            t_lat, t_lon = self.graph.nodes[target_node]
            d_lat = t_lat - self.lat
            d_lon = t_lon - self.lon
            dist = math.hypot(d_lat, d_lon)
            traffic_mult = self.graph.traffic_mults.get((self.current_node, target_node), 1.0)
            adjusted_mult = 1.0 + (traffic_mult - 1.0) * 0.75
            actual_speed = self.speed / adjusted_mult
            
            if dist < actual_speed:
                self.lat, self.lon = t_lat, t_lon
                self.current_node = target_node
                self.path.pop(0)
            else:
                self.lat += (d_lat / dist) * actual_speed
                self.lon += (d_lon / dist) * actual_speed
        
        self.marker.set_position(self.lat, self.lon)
