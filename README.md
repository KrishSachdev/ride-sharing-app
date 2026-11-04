# Ride-Sharing Simulator (ADSA Project)

A desktop ride-sharing simulator built with Python and Tkinter on real OpenStreetMap road networks. Developed as part of Advanced Data Structures and Algorithms (ADSA) coursework, it implements the core data structures and matching algorithms from scratch and visualizes how they compare.

## Features

- **Real road networks** — type any place name and the drive network is downloaded from OpenStreetMap (via OSMnx) at a configurable radius.
- **Live driver simulation** — spawn 20–300 drivers that wander the road graph; click anywhere on the map to request a ride and watch the matched driver navigate to the pickup point.
- **Three matching strategies**, implemented from scratch:
  - **Brute Force** — full Dijkstra sweep from the rider over the entire graph (baseline).
  - **Dijkstra + KD-Tree** — a KD-tree shortlists the k nearest drivers by straight-line distance, then a single multi-goal Dijkstra sweep finds the closest by road distance.
  - **A\* + KD-Tree** — same shortlist, then A\* per candidate with an admissible straight-line heuristic and lower-bound pruning.
- **Traffic simulation** — congestion multipliers on edges (heavier near the city center) that both routing and driver movement respect, rendered as red/orange overlays.
- **Benchmark mode** — optionally run all three algorithms on every request so the analytics compare them on identical scenarios.
- **Analytics dashboard** — live matplotlib charts of average execution time and nodes expanded per algorithm.

## Custom Data Structures

| Structure | File | Used for |
|---|---|---|
| Adjacency-list graph with traffic multipliers | `data_structures/graph.py` | The road network |
| Binary-heap priority queue (lazy deletion) | `data_structures/priority_queue.py` | Dijkstra / A\* frontier |
| KD-tree with k-nearest-neighbor search | `data_structures/kd_tree.py` | Shortlisting nearby drivers |

## Project Structure

```
├── main.py                  # Entry point (with dependency check)
├── requirements.txt
├── algorithms/
│   └── pathfinding.py       # Dijkstra, multi-goal Dijkstra, A*, driver matching
├── core/
│   └── simulation.py        # MovingDriver: wandering, pickup navigation
├── data_structures/
│   ├── graph.py
│   ├── kd_tree.py
│   └── priority_queue.py
├── ui/
│   ├── app.py               # Main window and tabs
│   ├── map_tab.py           # Map, drivers, traffic, ride requests
│   ├── analytics_tab.py     # Comparison charts
│   └── theme.py             # Dark-mode design system
└── tests/                   # pytest suite for structures + algorithms
```

## Requirements

- Python 3.10+ (Tkinter included in standard distributions)
- Internet connection (map tiles + OSM network downloads)
- Python packages: `osmnx`, `networkx`, `tkintermapview`, `matplotlib`

## Setup & Run

```bash
git clone https://github.com/KrishSachdev/ride-sharing-app.git
cd ride-sharing-app
pip install -r requirements.txt
python main.py
```

## How to Use

1. **Generate Map** — enter a location (e.g. "San Francisco Financial District"), pick a radius, and click *Generate Map*.
2. **Spawn** — choose a driver count and spawn them; they start wandering the network.
3. **Simulate Traffic** (optional) — apply congestion; *Clear* resets all roads to free flow.
4. **Pick an algorithm** — or tick *Benchmark all per request* to record all three per click.
5. **Click the map** — the nearest available driver is matched and drives to the rider; the console logs distance, runtime, and nodes expanded.
6. **Analytics tab** — compare average runtime and search-space size across algorithms.

## Running Tests

```bash
pip install pytest
python -m pytest tests/ -v
```
