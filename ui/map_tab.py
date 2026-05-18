import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import math
import random
import time

import osmnx as ox
import networkx as nx
import tkintermapview

from ui.theme import *
from data_structures.graph import Graph
from data_structures.kd_tree import KDTree
from algorithms.pathfinding import find_nearest_brute_force, find_nearest_dijkstra_kdtree, find_nearest_astar_kdtree
from core.simulation import MovingDriver


class MapTab:
    def __init__(self, parent, app_ref):
        self.parent = parent
        self.app = app_ref
        
        self.graph = Graph()
        self.drivers = {}
        self.traffic_lines = []
        self.driver_tree = None
        self.rider_node = None
        self.rider_marker = None
        self.highlighted_path = None
        self.boundary_polygon = None
        self.update_job = None

        self._build_ui()

    def _build_ui(self):
        main_frame = tk.Frame(self.parent, bg=BG_PRIMARY)
        main_frame.pack(fill=tk.BOTH, expand=True)

        sidebar = tk.Frame(main_frame, bg=BG_SECONDARY, width=320)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=0)
        sidebar.pack_propagate(False)

        inner = tk.Frame(sidebar, bg=BG_SECONDARY)
        inner.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        # ── CONTROLS
        self._section_label(inner, "🗺  MAP CONTROLS")
        btn_s = get_button_style()

        tk.Label(inner, text="Location:", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY).pack(anchor=tk.W, pady=(4, 0))
        self.location_var = tk.StringVar(value="San Francisco Financial District")
        tk.Entry(inner, textvariable=self.location_var, font=FONT_BODY, bg=BG_TERTIARY, fg=TEXT_PRIMARY, insertbackground="white").pack(fill=tk.X, pady=(2, 6))

        tk.Button(inner, text="⟳  Generate Map", command=self._reset_map, **btn_s).pack(fill=tk.X, pady=2)
        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)

        self._section_label(inner, "🚕  DRIVERS")
        spawn_frame = tk.Frame(inner, bg=BG_SECONDARY)
        spawn_frame.pack(fill=tk.X, pady=2)
        tk.Label(spawn_frame, text="Drivers:", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY).pack(side=tk.LEFT)
        self.driver_count_var = tk.StringVar(value="80")
        ttk.Combobox(spawn_frame, textvariable=self.driver_count_var, values=["20","50","80","150","300"], state="readonly", width=8).pack(side=tk.LEFT, padx=4)
        tk.Button(spawn_frame, text="Spawn", command=self._spawn_drivers, **btn_s).pack(side=tk.RIGHT)
        
        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)

        self._section_label(inner, "🚦  TRAFFIC")
        tk.Button(inner, text="Simulate Traffic", command=self._simulate_traffic, **btn_s).pack(fill=tk.X, pady=2)

        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)
        
        self._section_label(inner, "⚡  ALGORITHM")
        self.algo_var = tk.StringVar(value="A* + KD-Tree")
        tk.Radiobutton(inner, text="A* + KD-Tree", variable=self.algo_var, value="A* + KD-Tree", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY, selectcolor=BG_TERTIARY).pack(anchor=tk.W, padx=4)
        tk.Radiobutton(inner, text="Dijkstra + KD-Tree", variable=self.algo_var, value="Dijkstra + KD-Tree", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY, selectcolor=BG_TERTIARY).pack(anchor=tk.W, padx=4)
        tk.Radiobutton(inner, text="Brute Force", variable=self.algo_var, value="Brute Force", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY, selectcolor=BG_TERTIARY).pack(anchor=tk.W, padx=4)

        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)
        
        self._section_label(inner, "📊  CONSOLE")
        self.log_text = scrolledtext.ScrolledText(inner, height=12, bg=CONSOLE_BG, fg=CONSOLE_FG, font=FONT_CONSOLE, relief=tk.FLAT)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=4)

        # ── MAP WIDGET
        right_frame = tk.Frame(main_frame, bg=BG_PRIMARY)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        status_frame = tk.Frame(right_frame, bg=BG_PRIMARY)
        status_frame.pack(fill=tk.X, padx=10, pady=(8, 4))
        self.status_var = tk.StringVar(value="Type a location and Generate Map.")
        tk.Label(status_frame, textvariable=self.status_var, font=FONT_SMALL_ITALIC, bg=BG_PRIMARY, fg=ACCENT_PRIMARY).pack(side=tk.LEFT)

        canvas_frame = tk.Frame(right_frame, bg=ACCENT_PRIMARY, padx=2, pady=2)
        canvas_frame.pack(padx=10, pady=(0, 10), fill=tk.BOTH, expand=True)

        self.map_widget = tkintermapview.TkinterMapView(canvas_frame, corner_radius=0)
        self.map_widget.pack(fill="both", expand=True)
        self.map_widget.add_left_click_map_command(self._on_map_click)

    def _section_label(self, parent, text):
        tk.Label(parent, text=text, font=FONT_BODY_BOLD, bg=BG_SECONDARY, fg=TEXT_PRIMARY).pack(anchor=tk.W, pady=(6, 0))

    def _log(self, msg):
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)

    def _reset_map(self):
        self.graph = Graph()
        if self.update_job:
            self.parent.after_cancel(self.update_job)
        for d in self.drivers.values():
            d.marker.delete()
        self.drivers.clear()
        self.driver_tree = None
        self.rider_node = None
        if self.rider_marker:
            self.rider_marker.delete()
            self.rider_marker = None
        if self.highlighted_path:
            self.highlighted_path.delete()
            self.highlighted_path = None
        if self.boundary_polygon:
            self.boundary_polygon.delete()
            self.boundary_polygon = None
        for line in self.traffic_lines:
            line.delete()
        self.traffic_lines.clear()

        self._generate_map()

    def _generate_map(self):
        ox.settings.use_cache = True
        ox.settings.log_console = False
        loc = self.location_var.get()
        self.status_var.set(f"Loading {loc}... Please wait")
        self.parent.update()
        
        # Map loading overlay feature
        overlay = tk.Label(self.map_widget, text=f"Downloading OSM Graph\n{loc}...", bg="#000", fg="#fff", font=("Segoe UI", 16))
        overlay.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        self.parent.update()

        def load_graph():
            try:
                try:
                    lat, lon = ox.geocoder.geocode(loc)
                    self.parent.after(0, lambda: self.map_widget.set_position(lat, lon))
                    self.parent.after(0, lambda: self.map_widget.set_zoom(15))
                    G_ox = ox.graph_from_point((lat, lon), dist=1500, network_type='drive')
                except Exception:
                    G_ox = ox.graph_from_address(loc, dist=1500, network_type='drive')
                
                G_un = G_ox.to_undirected()
                largest_cc = max(nx.connected_components(G_un), key=len)
                G_ox = G_ox.subgraph(largest_cc)

                for node, data in G_ox.nodes(data=True):
                    self.graph.add_node(node, data['y'], data['x'])

                for u, v, data in G_ox.edges(data=True):
                    if 'length' in data: dist = data['length']
                    else: dist = math.hypot(self.graph.nodes[u][0] - self.graph.nodes[v][0], self.graph.nodes[u][1] - self.graph.nodes[v][1]) * 111000
                    self.graph.add_edge(u, v, dist)
                
                self.parent.after(0, lambda: overlay.destroy())
                self.parent.after(0, lambda: self.status_var.set("Map Loaded! Click 'Spawn Drivers'"))
                self.parent.after(0, lambda: self._log(f"[MAP] Loaded {len(self.graph.nodes)} nodes."))
            except Exception as e:
                self.parent.after(0, lambda: overlay.destroy())
                self.parent.after(0, lambda: self.status_var.set("Failed to load map network."))
                self.parent.after(0, lambda: messagebox.showerror("Map Error", str(e)))
                
        threading.Thread(target=load_graph, daemon=True).start()

    def _spawn_drivers(self):
        for d in self.drivers.values():
            d.marker.delete()
        self.drivers.clear()
        if not self.graph.nodes:
            messagebox.showinfo("Error", "Graph not loaded.")
            return
            
        nodes = list(self.graph.nodes.keys())
        num_drivers = int(self.driver_count_var.get())
        for i in range(num_drivers):
            node = random.choice(nodes)
            self.drivers[f"D{i}"] = MovingDriver(f"D{i}", node, self.graph, self.map_widget)
            
        self._log(f"[DRIVERS] Spawned {num_drivers} drivers.")
        self.status_var.set(f"{num_drivers} Drivers Spawned.")
        
        if self.update_job:
            self.parent.after_cancel(self.update_job)
        self._update_driver_positions()

    def _update_driver_positions(self):
        for driver in self.drivers.values():
            driver.update_position()
        self.update_job = self.parent.after(50, self._update_driver_positions)

    def _simulate_traffic(self):
        if not self.graph.nodes: return
        for line in self.traffic_lines: line.delete()
        self.traffic_lines.clear()

        lats = [n[0] for n in self.graph.nodes.values()]
        lons = [n[1] for n in self.graph.nodes.values()]
        center_lat = sum(lats)/len(lats)
        center_lon = sum(lons)/len(lons)
        max_dist = max(math.hypot(lat - center_lat, lon - center_lon) for lat, lon in zip(lats, lons))
        if max_dist == 0: max_dist = 1
        
        edges_rendered = set()
        count = 0
        for u, v_list in self.graph.edges.items():
            for v, bw in v_list:
                if (u,v) in edges_rendered or (v,u) in edges_rendered: continue
                edges_rendered.add((u,v))
                
                ux, uy = self.graph.nodes[u]
                vx, vy = self.graph.nodes[v]
                mid_x, mid_y = (ux+vx)/2, (uy+vy)/2
                d_center = math.hypot(mid_x - center_lat, mid_y - center_lon)
                zone_factor = 1.0 - (d_center/max_dist)*0.6
                prob_heavy = 0.4 * zone_factor * 1.5
                r = random.random()
                
                if r < prob_heavy:
                    mult = random.uniform(2.5, 5.0)
                    color = "red"
                elif r < prob_heavy + 0.2:
                    mult = random.uniform(1.5, 2.4)
                    color = "orange"
                else:
                    mult = random.uniform(1.0, 1.2)
                    color = None
                
                self.graph.set_traffic(u, v, mult)
                if color:
                    line = self.map_widget.set_path([(ux,uy), (vx,vy)], color=color, width=2)
                    self.traffic_lines.append(line)
                    count += 1
                    
        self._log(f"[TRAFFIC] Simulated congestion on {count} edges.")

    def _on_map_click(self, coords):
        if not self.drivers:
            self.status_var.set("Spawn drivers first!")
            return
            
        lat, lon = coords
        if self.rider_marker:
            self.rider_marker.delete()
        if self.highlighted_path:
            self.highlighted_path.delete()
            self.highlighted_path = None

        self.rider_node = min(
            self.graph.nodes,
            key=lambda n: math.hypot(self.graph.nodes[n][0] - lat, self.graph.nodes[n][1] - lon)
        )
        n_lat, n_lon = self.graph.nodes[self.rider_node]
        self.rider_marker = self.map_widget.set_marker(
            n_lat, n_lon, text="Rider", marker_color_outside="green", marker_color_circle="lightgreen"
        )

        d_nodes = [d.current_node for d in self.drivers.values()]
        algo = self.algo_var.get()

        if algo == "Brute Force":
            res = find_nearest_brute_force(self.graph, self.rider_node, d_nodes)
        elif algo == "Dijkstra + KD-Tree":
            res = find_nearest_dijkstra_kdtree(self.graph, self.rider_node, d_nodes, self.driver_tree, k=5)
        else:
            res = find_nearest_astar_kdtree(self.graph, self.rider_node, d_nodes, self.driver_tree, k=5)

        best_driver_node = res['driver_node']
        if best_driver_node is None:
            self._log("No route found to driver.")
            return

        best_driver_id = next(d.id for d in self.drivers.values() if d.current_node == best_driver_node)
        driver = self.drivers[best_driver_id]

        path_nodes = res['path']
        if path_nodes:
            path_nodes.reverse() # Fix Driver -> Rider path assignment
            driver.path = path_nodes 
            driver.assigned_rider = True 
            coords_path = [self.graph.nodes[n] for n in path_nodes]
            if len(coords_path) >= 2:
                self.highlighted_path = self.map_widget.set_path(coords_path, color="purple", width=4)
            for d_id, d in list(self.drivers.items()):
                if d_id != best_driver_id:
                    d.marker.delete()
                    del self.drivers[d_id]
                    
        self._log(f"[{res['algorithm']}] Dispatched {best_driver_id} in {res['elapsed_ms']:.2f} ms | Expanded: {res['expanded']}")
        self.status_var.set(f"Driver route established.")
        
        if hasattr(self.app, 'analytics_tab') and self.app.analytics_tab:
            self.app.analytics_tab.on_result_update(res)
