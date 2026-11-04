import tkinter as tk
from tkinter import ttk
from ui.theme import *

class RideSharingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OSM Ride-Sharing")
        self.root.configure(bg=BG_PRIMARY)
        try:
            self.root.state('zoomed')  # Windows / some Linux WMs
        except tk.TclError:
            self.root.geometry("1400x900")
        self._configure_styles()
        self._build_ui()

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TNotebook', background=BG_PRIMARY, borderwidth=0)
        style.configure('TNotebook.Tab', background=BG_SECONDARY, foreground=TEXT_SECONDARY, padding=[16, 8], font=FONT_BODY_BOLD)
        style.map('TNotebook.Tab', background=[('selected', ACCENT_PRIMARY)], foreground=[('selected', '#ffffff')])
        style.configure('TFrame', background=BG_PRIMARY)
        style.configure('TSeparator', background=PANEL_BORDER)

    def _build_ui(self):
        accent_bar = tk.Frame(self.root, bg=ACCENT_PRIMARY, height=4)
        accent_bar.pack(fill=tk.X)
        header = tk.Frame(self.root, bg=BG_PRIMARY)
        header.pack(fill=tk.X, padx=16, pady=(12, 4))
        tk.Label(header, text="🚗 OSM Ride-Sharing System", font=FONT_HEADING, bg=BG_PRIMARY, fg=TEXT_PRIMARY).pack(side=tk.LEFT)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=(4, 8))

        map_frame = tk.Frame(self.notebook, bg=BG_PRIMARY)
        self.notebook.add(map_frame, text="  🗺  Interactive Map  ")
        from ui.map_tab import MapTab
        self.map_tab = MapTab(map_frame, self)
        analytics_frame = tk.Frame(self.notebook, bg=BG_PRIMARY)
        self.notebook.add(analytics_frame, text="  📊  Analytics  ")
        from ui.analytics_tab import AnalyticsTab
        self.analytics_tab = AnalyticsTab(analytics_frame, self)
        
        footer = tk.Frame(self.root, bg=BG_SECONDARY, height=28)
        footer.pack(fill=tk.X)
        tk.Label(footer, text="  Ride-Sharing Simulator │ OpenStreetMap │ Dijkstra · A* │ KD-Tree", font=FONT_TINY, bg=BG_SECONDARY, fg=TEXT_MUTED).pack(side=tk.LEFT, pady=4)
