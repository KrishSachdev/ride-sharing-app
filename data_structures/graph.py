class Graph:
    def __init__(self):
        self.edges = {}
        self.nodes = {}
        self.traffic_mults = {}

    def add_node(self, node_id, lat, lon):
        self.nodes[node_id] = (lat, lon)
        if node_id not in self.edges:
            self.edges[node_id] = []

    def add_edge(self, from_node, to_node, weight):
        if from_node == to_node:
            return  # self-loops contribute nothing to routing
        self.edges.setdefault(from_node, []).append((to_node, weight))
        self.edges.setdefault(to_node, []).append((from_node, weight))
        self.traffic_mults[(from_node, to_node)] = 1.0
        self.traffic_mults[(to_node, from_node)] = 1.0

    def num_edges(self):
        return sum(len(adj) for adj in self.edges.values()) // 2

    def reset_traffic(self):
        for key in self.traffic_mults:
            self.traffic_mults[key] = 1.0

    def get_neighbors(self, node_id):
        return [(nxt, w * self.traffic_mults.get((node_id, nxt), 1.0)) for nxt, w in self.edges.get(node_id, [])]
        
    def set_traffic(self, u, v, mult):
        self.traffic_mults[(u, v)] = mult
        self.traffic_mults[(v, u)] = mult
