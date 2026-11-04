import importlib.util
import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

REQUIRED_PACKAGES = ("osmnx", "networkx", "tkintermapview", "matplotlib")

def check_dependencies():
    missing = [pkg for pkg in REQUIRED_PACKAGES if importlib.util.find_spec(pkg) is None]
    if missing:
        sys.exit(
            "Missing required packages: " + ", ".join(missing) + "\n"
            "Install them with:\n"
            "    pip install -r requirements.txt"
        )

def main():
    check_dependencies()
    import tkinter as tk
    from ui.app import RideSharingApp

    root = tk.Tk()
    RideSharingApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
