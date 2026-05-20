"""Main application window with Notebook tabs."""

import tkinter as tk
from tkinter import ttk

from constants import APP_TITLE, APP_MIN_WIDTH, APP_MIN_HEIGHT
from worker import AsyncWorker
from split_tab import SplitTab
from merge_tab import MergeTab


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.minsize(APP_MIN_WIDTH, APP_MIN_HEIGHT)

        # Center the window
        self.root.update_idletasks()
        w = max(APP_MIN_WIDTH, self.root.winfo_width())
        h = max(APP_MIN_HEIGHT, self.root.winfo_height())
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # Shared worker
        self.worker = AsyncWorker()
        self.worker.root = root

        # Notebook with tabs
        notebook = ttk.Notebook(root)
        notebook.pack(fill=tk.BOTH, expand=True)

        self.split_tab = SplitTab(notebook, self.worker)
        self.merge_tab = MergeTab(notebook, self.worker)
        notebook.add(self.split_tab, text="  拆分 PDF  ")
        notebook.add(self.merge_tab, text="  合并 PDF  ")

        # Shared status bar
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(
            root, textvariable=self.status_var,
            relief=tk.SUNKEN, anchor=tk.W, padding=(8, 3),
        )
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
