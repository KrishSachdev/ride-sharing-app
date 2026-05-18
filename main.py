import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import tkinter as tk
from ui.app import RideSharingApp

def main():
    root = tk.Tk()
    app = RideSharingApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
