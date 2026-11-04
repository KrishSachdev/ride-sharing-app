import tkinter as tk
from tkinter import ttk
from ui.theme import *

_mpl_imported = False
plt = None
FigureCanvasTkAgg = None
Figure = None

def _ensure_mpl():
    global _mpl_imported, plt, FigureCanvasTkAgg, Figure
    if not _mpl_imported:
        import matplotlib
        matplotlib.use('TkAgg')
        import matplotlib.pyplot as _plt
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg as _FC
        from matplotlib.figure import Figure as _Fig
        plt = _plt
        FigureCanvasTkAgg = _FC
        Figure = _Fig
        apply_mpl_style()
        _mpl_imported = True

# Fixed palette so each algorithm keeps its color regardless of the order
# results arrive in.
ALGO_ORDER = ["Brute Force", "Dijkstra", "A*"]
ALGO_TIME_COLORS = {"Brute Force": DANGER, "Dijkstra": ACCENT_SECONDARY, "A*": ACCENT_PRIMARY}
ALGO_EXP_COLORS = {"Brute Force": WARNING, "Dijkstra": INFO, "A*": "#c084fc"}

class AnalyticsTab:
    def __init__(self, parent, app_ref):
        self.parent = parent
        self.app = app_ref
        self.algo_results = []
        self._build_ui()

    def _build_ui(self):
        _ensure_mpl()
        ctrl = tk.Frame(self.parent, bg=BG_PRIMARY)
        ctrl.pack(fill=tk.X, padx=12, pady=(10, 4))
        tk.Label(ctrl, text="📊 Analytics Dashboard", font=FONT_SUBHEADING, bg=BG_PRIMARY, fg=TEXT_PRIMARY).pack(side=tk.LEFT)
        self.count_var = tk.StringVar(value="0 requests recorded")
        tk.Label(ctrl, textvariable=self.count_var, font=FONT_SMALL_ITALIC, bg=BG_PRIMARY, fg=TEXT_SECONDARY).pack(side=tk.LEFT, padx=12)
        btn_s = get_button_style()
        tk.Button(ctrl, text="🗑 Clear Data", command=self.clear_data, **btn_s).pack(side=tk.RIGHT, padx=4)
        tk.Button(ctrl, text="⟳ Refresh Data", command=self.refresh_all, **btn_s).pack(side=tk.RIGHT, padx=4)

        self.fig = Figure(figsize=(14, 6), dpi=96)
        self.fig.patch.set_facecolor(BG_PRIMARY)
        
        # 1x2 Grid format as requested
        self.fig.subplots_adjust(wspace=0.30, left=0.06, right=0.97, top=0.92, bottom=0.1)
        self.axes = self.fig.subplots(1, 2)
        
        self.canvas_widget = FigureCanvasTkAgg(self.fig, master=self.parent)
        self.canvas_widget.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))
        self._draw_placeholders()

    def _draw_placeholders(self):
        titles = ["Algorithm Execution Time", "Search Space Efficiency"]
        for idx, ax in enumerate(self.axes.flat):
            ax.set_facecolor(BG_TERTIARY)
            ax.set_title(titles[idx], fontsize=12, color=TEXT_PRIMARY, fontweight='bold', pad=12)
            ax.text(0.5, 0.5, "Awaiting Data (Click Map)", transform=ax.transAxes, ha='center', va='center', color=TEXT_MUTED, fontsize=12, style='italic')
            ax.tick_params(colors=TEXT_SECONDARY, labelsize=9)
            for spine in ax.spines.values():
                spine.set_color(PANEL_BORDER)
        self.canvas_widget.draw()

    def on_result_update(self, result):
        self.algo_results.append(result)
        self.refresh_all()  # keep charts live; no manual refresh needed

    def on_results_update(self, results):
        self.algo_results.extend(results)
        self.refresh_all()

    def clear_data(self):
        self.algo_results.clear()
        self.count_var.set("0 requests recorded")
        for ax in self.axes.flat: ax.clear()
        self._draw_placeholders()

    def refresh_all(self):
        self.count_var.set(f"{len(self.algo_results)} requests recorded")
        for ax in self.axes.flat: ax.clear()
        self._plot_algo_bar(self.axes[0], self.axes[1])
        self.canvas_widget.draw()

    def _style_ax(self, ax, title, xl, yl):
        ax.set_facecolor(BG_TERTIARY)
        ax.set_title(title, fontsize=12, color=TEXT_PRIMARY, fontweight='bold', pad=12)
        if xl: ax.set_xlabel(xl, fontsize=10, color=TEXT_SECONDARY)
        if yl: ax.set_ylabel(yl, fontsize=10, color=TEXT_SECONDARY)
        ax.tick_params(colors=TEXT_SECONDARY, labelsize=9)
        for spine in ax.spines.values(): spine.set_color(PANEL_BORDER)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

    def _plot_algo_bar(self, ax1, ax2):
        self._style_ax(ax1, "Execution Time (ms)", "", "Time (ms)")
        self._style_ax(ax2, "Search Space Efficiency", "", "Nodes Examined")
        if not self.algo_results: return
        
        agg_t = {}; agg_e = {}; cnt = {}
        for r in self.algo_results:
            nm = r['algorithm']
            clean_nm = nm.split(' +')[0] if '+' in nm else nm
            agg_t[clean_nm] = agg_t.get(clean_nm, 0) + r['elapsed_ms']
            agg_e[clean_nm] = agg_e.get(clean_nm, 0) + r['expanded']
            cnt[clean_nm] = cnt.get(clean_nm, 0) + 1

        names = [n for n in ALGO_ORDER if n in cnt] + [n for n in cnt if n not in ALGO_ORDER]
        times = [agg_t[n]/cnt[n] for n in names]
        expanded = [agg_e[n]/cnt[n] for n in names]

        c_time = [ALGO_TIME_COLORS.get(n, ACCENT_PRIMARY) for n in names]
        c_exp = [ALGO_EXP_COLORS.get(n, INFO) for n in names]
        
        w = 0.5
        bars1 = ax1.bar(names, times, width=w, color=c_time, alpha=0.85)
        bars2 = ax2.bar(names, expanded, width=w, color=c_exp, alpha=0.85)
        
        for b, v in zip(bars1, times):
            ax1.text(b.get_x()+b.get_width()/2, b.get_height(), f'{v:.1f}', ha='center', va='bottom', fontsize=9, color=TEXT_PRIMARY, fontweight='bold')
        for b, v in zip(bars2, expanded):
            ax2.text(b.get_x()+b.get_width()/2, b.get_height(), f'{int(v)}', ha='center', va='bottom', fontsize=9, color=TEXT_PRIMARY, fontweight='bold')
