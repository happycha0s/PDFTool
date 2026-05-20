"""Entry point for the PDF Splitter & Merger application."""

import sys
import os

# Ensure the src directory is on the path (for PyInstaller onefile compat)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if __name__ == "__main__":
    import tkinter as tk
    from app import App

    root = tk.Tk()
    App(root)
    root.mainloop()
