import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import math
import random

import osmnx as ox
import networkx as nx
import tkintermapview

from ui.theme import *
from data_structures.graph import Graph
from algorithms.pathfinding import (
    approx_distance_m,
    find_nearest_brute_force,
    find_nearest_dijkstra_kdtree,
    find_nearest_astar_kdtree,
)
from core.simulation import MovingDriver

MAX_TRAFFIC_LINES = 500  # cap rendered congestion overlays to keep the map responsive


class MapTab:
    def __init__(self, parent, app_ref):
        self.parent = parent
        self.app = app_ref

        self.graph = Graph()
        self.drivers = {}
        self.traffic_lines = []
        self.rider_node = None
        self.rider_marker = None
        self.highlighted_path = None
        self.boundary_polygon = None
        self.update_job = None
        self.active_driver = None
        self._load_token = 0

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

        radius_frame = tk.Frame(inner, bg=BG_SECONDARY)
        radius_frame.pack(fill=tk.X, pady=2)
        tk.Label(radius_frame, text="Radius (m):", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY).pack(side=tk.LEFT)
        self.radius_var = tk.StringVar(value="1500")
        ttk.Combobox(radius_frame, textvariable=self.radius_var, values=["800", "1200", "1500", "2000", "3000"], state="readonly", width=8).pack(side=tk.LEFT, padx=4)

        tk.Button(inner, text="⟳  Generate Map", command=self._reset_map, **btn_s).pack(fill=tk.X, pady=2)
        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)

        self._section_label(inner, "🚕  DRIVERS")
        spawn_frame = tk.Frame(inner, bg=BG_SECONDARY)
        spawn_frame.pack(fill=tk.X, pady=2)
        tk.Label(spawn_frame, text="Drivers:", font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY).pack(side=tk.LEFT)
        self.driver_count_var = tk.StringVar(value="80")
        ttk.Combobox(spawn_frame, textvariable=self.driver_count_var, values=["20", "50", "80", "150", "300"], state="readonly", width=8).pack(side=tk.LEFT, padx=4)
        tk.Button(spawn_frame, text="Spawn", command=self._spawn_drivers, **btn_s).pack(side=tk.RIGHT)

        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)

        self._section_label(inner, "🚦  TRAFFIC")
        traffic_frame = tk.Frame(inner, bg=BG_SECONDARY)
        traffic_frame.pack(fill=tk.X, pady=2)
        tk.Button(traffic_frame, text="Simulate Traffic", command=self._simulate_traffic, **btn_s).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        tk.Button(traffic_frame, text="Clear", command=self._clear_traffic, **btn_s).pack(side=tk.RIGHT)

        ttk.Separator(inner, orient='horizontal').pack(fill=tk.X, pady=10)

        self._section_label(inner, "⚡  ALGORITHM")
        self.algo_var = tk.StringVar(value="A* + KD-Tree")
        for algo in ("A* + KD-Tree", "Dijkstra + KD-Tree", "Brute Force"):
            tk.Radiobutton(inner, text=algo, variable=self.algo_var, value=algo, font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY, selectcolor=BG_TERTIARY, activebackground=BG_SECONDARY, activeforeground=TEXT_PRIMARY).pack(anchor=tk.W, padx=4)
        self.benchmark_var = tk.BooleanVar(value=False)
        tk.Checkbutton(inner, text="Benchmark all per request", variable=self.benchmark_var, font=FONT_SMALL, bg=BG_SECONDARY, fg=TEXT_SECONDARY, selectcolor=BG_TERTIARY, activebackground=BG_SECONDARY, activeforeground=TEXT_PRIMARY).pack(anchor=tk.W, padx=4, pady=(4, 0))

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

    def _clear_ride_state(self):
        if self.active_driver and self.active_driver.id in self.drivers:
            self.active_driver.release()
        self.active_driver = None
        self.rider_node = None
        if self.rider_marker:
            self.rider_marker.delete()
            self.rider_marker = None
        if self.highlighted_path:
            self.highlighted_path.delete()
            self.highlighted_path = None

    def _clear_drivers(self):
        if self.update_job:
            self.parent.after_cancel(self.update_job)
            self.update_job = None
        for d in self.drivers.values():
            d.remove()
        self.drivers.clear()

    def _reset_map(self):
        self._clear_ride_state()
        self._clear_drivers()
        self.graph = Graph()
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
        loc = self.location_var.get().strip()
        radius = int(self.radius_var.get())
        if not loc:
            self.status_var.set("Enter a location first.")
            return

        self._load_token += 1
        token = self._load_token
        self.status_var.set(f"Loading {loc}... Please wait")

        overlay = tk.Label(self.map_widget, text=f"Downloading OSM Graph\n{loc}...", bg="#000", fg="#fff", font=("Segoe UI", 16))
        overlay.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        self.parent.update()

        def load_graph():
            try:
                center = None
                try:
                    lat, lon = ox.geocoder.geocode(loc)
                    center = (lat, lon)
                    G_ox = ox.graph_from_point((lat, lon), dist=radius, network_type='drive')
                except Exception:
                    G_ox = ox.graph_from_address(loc, dist=radius, network_type='drive')

                G_un = G_ox.to_undirected()
                largest_cc = max(nx.connected_components(G_un), key=len)
                G_un = G_un.subgraph(largest_cc)

                # Build into a local graph so a half-finished download never
                # leaks into the UI (the user can click Generate again mid-load).
                graph = Graph()
                for node, data in G_un.nodes(data=True):
                    graph.add_node(node, data['y'], data['x'])

                # OSM multigraphs carry parallel edges (and the directed source
                # has both directions); collapse each pair to its shortest edge.
                best_len = {}
                for u, v, data in G_un.edges(data=True):
                    if u == v:
                        continue
                    key = (u, v) if u <= v else (v, u)
                    if 'length' in data:
                        dist = data['length']
                    else:
                        dist = approx_distance_m(graph.nodes[u], graph.nodes[v])
                    if key not in best_len or dist < best_len[key]:
                        best_len[key] = dist
                for (u, v), dist in best_len.items():
                    graph.add_edge(u, v, dist)

                def apply_result():
                    overlay.destroy()
                    if token != self._load_token:
                        return  # a newer load superseded this one
                    self.graph = graph
                    if center:
                        c_lat, c_lon = center
                    else:
                        c_lat = sum(p[0] for p in graph.nodes.values()) / len(graph.nodes)
                        c_lon = sum(p[1] for p in graph.nodes.values()) / len(graph.nodes)
                    self.map_widget.set_position(c_lat, c_lon)
                    self.map_widget.set_zoom(15)
                    self.status_var.set("Map Loaded! Click 'Spawn' to add drivers.")
                    self._log(f"[MAP] Loaded {len(graph.nodes)} nodes, {graph.num_edges()} edges ({radius} m radius).")

                self.parent.after(0, apply_result)
            except Exception as e:
                err_msg = str(e)  # bind now: `e` is cleared once the except block exits

                def report_failure():
                    overlay.destroy()
                    if token != self._load_token:
                        return
                    self.status_var.set("Failed to load map network.")
                    messagebox.showerror("Map Error", err_msg)

                self.parent.after(0, report_failure)

        threading.Thread(target=load_graph, daemon=True).start()

    def _spawn_drivers(self):
        if not self.graph.nodes:
            messagebox.showinfo("Error", "Graph not loaded.")
            return
        self._clear_ride_state()
        self._clear_drivers()

        nodes = list(self.graph.nodes.keys())
        num_drivers = int(self.driver_count_var.get())
        for i in range(num_drivers):
            node = random.choice(nodes)
            self.drivers[f"D{i}"] = MovingDriver(f"D{i}", node, self.graph, self.map_widget)

        self._log(f"[DRIVERS] Spawned {num_drivers} drivers.")
        self.status_var.set(f"{num_drivers} Drivers Spawned. Click the map to request a ride.")
        self._update_driver_positions()

    def _update_driver_positions(self):
        for driver in list(self.drivers.values()):
            driver.update_position()
        self.update_job = self.parent.after(50, self._update_driver_positions)

    def _simulate_traffic(self):
        if not self.graph.nodes: return
        for line in self.traffic_lines: line.delete()
        self.traffic_lines.clear()

        lats = [n[0] for n in self.graph.nodes.values()]
        lons = [n[1] for n in self.graph.nodes.values()]
        center_lat = sum(lats) / len(lats)
        center_lon = sum(lons) / len(lons)
        max_dist = max(math.hypot(lat - center_lat, lon - center_lon) for lat, lon in zip(lats, lons))
        if max_dist == 0: max_dist = 1

        edges_rendered = set()
        congested = 0
        for u, v_list in self.graph.edges.items():
            for v, bw in v_list:
                if (u, v) in edges_rendered or (v, u) in edges_rendered: continue
                edges_rendered.add((u, v))

                ux, uy = self.graph.nodes[u]
                vx, vy = self.graph.nodes[v]
                mid_x, mid_y = (ux + vx) / 2, (uy + vy) / 2
                d_center = math.hypot(mid_x - center_lat, mid_y - center_lon)
                zone_factor = 1.0 - (d_center / max_dist) * 0.6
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
                    congested += 1
                    if len(self.traffic_lines) < MAX_TRAFFIC_LINES:
                        line = self.map_widget.set_path([(ux, uy), (vx, vy)], color=color, width=2)
                        self.traffic_lines.append(line)

        self._log(f"[TRAFFIC] Congestion on {congested} edges ({len(self.traffic_lines)} shown on map).")
        self.status_var.set("Traffic updated. Routes now account for congestion.")

    def _clear_traffic(self):
        if not self.graph.nodes: return
        for line in self.traffic_lines: line.delete()
        self.traffic_lines.clear()
        self.graph.reset_traffic()
        self._log("[TRAFFIC] Cleared — all roads back to free flow.")
        self.status_var.set("Traffic cleared.")

    def _on_map_click(self, coords):
        if not self.drivers:
            self.status_var.set("Spawn drivers first!")
            return
        if not self.graph.nodes:
            return

        # A new request supersedes any ride in progress.
        self._clear_ride_state()

        lat, lon = coords
        self.rider_node = min(
            self.graph.nodes,
            key=lambda n: math.hypot(self.graph.nodes[n][0] - lat, self.graph.nodes[n][1] - lon)
        )
        n_lat, n_lon = self.graph.nodes[self.rider_node]
        self.rider_marker = self.map_widget.set_marker(
            n_lat, n_lon, text="Rider", marker_color_outside="green", marker_color_circle="lightgreen"
        )

        idle_drivers = [d for d in self.drivers.values() if not d.assigned_rider]
        if not idle_drivers:
            self.status_var.set("All drivers are busy!")
            return

        # Snapshot node → drivers so the match can be resolved back to a
        # driver object even when several drivers share a node.
        node_to_drivers = {}
        for d in idle_drivers:
            node_to_drivers.setdefault(d.current_node, []).append(d)
        d_nodes = list(node_to_drivers.keys())

        algos = {
            "Brute Force": lambda: find_nearest_brute_force(self.graph, self.rider_node, d_nodes),
            "Dijkstra + KD-Tree": lambda: find_nearest_dijkstra_kdtree(self.graph, self.rider_node, d_nodes, k=5),
            "A* + KD-Tree": lambda: find_nearest_astar_kdtree(self.graph, self.rider_node, d_nodes, k=5),
        }
        selected = self.algo_var.get()
        results_for_analytics = []

        if self.benchmark_var.get():
            # Run every algorithm on the identical scenario so the analytics
            # comparison is apples-to-apples; dispatch with the selected one.
            all_res = {name: fn() for name, fn in algos.items()}
            res = all_res[selected]
            results_for_analytics = list(all_res.values())
            for r in all_res.values():
                self._log(f"[{r['algorithm']}] {r['cost']:.0f} m | {r['elapsed_ms']:.2f} ms | Expanded: {r['expanded']}")
        else:
            res = algos[selected]()
            results_for_analytics = [res]

        best_driver_node = res['driver_node']
        path_nodes = res['path']
        if best_driver_node is None or not path_nodes:
            self._log("No route found to any driver.")
            self.status_var.set("No reachable driver found.")
            return

        driver = node_to_drivers[best_driver_node][0]

        path_nodes = list(reversed(path_nodes))  # rider→driver becomes driver→rider
        driver.assign_ride(path_nodes, on_arrival=self._on_pickup)
        self.active_driver = driver
        coords_path = [self.graph.nodes[n] for n in path_nodes]
        if len(coords_path) >= 2:
            self.highlighted_path = self.map_widget.set_path(coords_path, color="purple", width=4)

        self._log(f"[{res['algorithm']}] Dispatched {driver.id} | {res['cost']:.0f} m | {res['elapsed_ms']:.2f} ms | Expanded: {res['expanded']}")
        self.status_var.set(f"{driver.id} is on the way ({res['cost']:.0f} m).")

        if hasattr(self.app, 'analytics_tab') and self.app.analytics_tab:
            self.app.analytics_tab.on_results_update(results_for_analytics)

    def _on_pickup(self, driver):
        self._log(f"[PICKUP] {driver.id} reached the rider.")
        driver.set_busy(False)
        if driver is self.active_driver:
            self.status_var.set(f"{driver.id} picked up the rider!")
            self.active_driver = None
            self.rider_node = None
            if self.rider_marker:
                self.rider_marker.delete()
                self.rider_marker = None
            if self.highlighted_path:
                self.highlighted_path.delete()
                self.highlighted_path = None
