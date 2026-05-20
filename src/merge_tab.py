"""Merge tab: UI for merging PDFs with drag-and-drop reorder."""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import pdf_operations
import constants


class ReorderableListbox(tk.Listbox):
    """A Listbox that supports drag-and-drop item reordering with the mouse."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._drag_active = False
        self._drag_start_idx = None
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._drag_threshold = 5

        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_motion)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _on_press(self, event):
        idx = self.nearest(event.y)
        if idx is not None and self.size() > 0:
            self._drag_start_idx = idx
            self._drag_start_x = event.x_root
            self._drag_start_y = event.y_root
            self._drag_active = False
            self.selection_clear(0, tk.END)
            self.selection_set(idx)
            self.activate(idx)

    def _on_motion(self, event):
        if self._drag_start_idx is None:
            return
        if not self._drag_active:
            dx = abs(event.x_root - self._drag_start_x)
            dy = abs(event.y_root - self._drag_start_y)
            if dx < self._drag_threshold and dy < self._drag_threshold:
                return
            self._drag_active = True
            self.configure(cursor="sb_v_double_arrow")

        current_idx = self.nearest(event.y)
        if current_idx is None or current_idx == self._drag_start_idx:
            return
        if current_idx < 0 or current_idx >= self.size():
            return

        # Move the item
        text = self.get(self._drag_start_idx)
        self.delete(self._drag_start_idx)
        self.insert(current_idx, text)
        self.selection_clear(0, tk.END)
        self.selection_set(current_idx)
        self.activate(current_idx)
        self._drag_start_idx = current_idx

    def _on_release(self, event):
        self._drag_active = False
        self._drag_start_idx = None
        self.configure(cursor="")


class MergeTab(ttk.Frame):
    def __init__(self, master, worker):
        super().__init__(master, padding=16)
        self.worker = worker
        self._file_paths = []  # full paths, parallel to listbox items
        self.output_dir = tk.StringVar()
        self.output_name = tk.StringVar(value="merged_output")
        self._build()

    def _build(self):
        # --- File list ---
        list_label = ttk.Label(self, text="要合并的文件（可拖拽排序，或使用下方按钮）：")
        list_label.pack(anchor=tk.W, pady=(0, 4))

        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self._listbox = ReorderableListbox(
            list_frame, selectmode=tk.SINGLE, height=10,
        )
        scrollbar = ttk.Scrollbar(
            list_frame, orient=tk.VERTICAL, command=self._listbox.yview,
        )
        self._listbox.configure(yscrollcommand=scrollbar.set)
        self._listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons for the list
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, pady=(0, 12))

        ttk.Button(btn_frame, text="添加 PDF ...", command=self._add_files).pack(
            side=tk.LEFT, padx=(0, 6),
        )
        ttk.Button(btn_frame, text="移除选中", command=self._remove_selected).pack(
            side=tk.LEFT, padx=(0, 6),
        )
        ttk.Button(btn_frame, text="上移", command=self._move_up).pack(
            side=tk.LEFT, padx=(0, 6),
        )
        ttk.Button(btn_frame, text="下移", command=self._move_down).pack(
            side=tk.LEFT,
        )

        # --- Output directory ---
        out_dir_frame = ttk.Frame(self)
        out_dir_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(out_dir_frame, text="输出目录：").pack(side=tk.LEFT)
        self._out_entry = ttk.Entry(
            out_dir_frame, textvariable=self.output_dir, width=52,
        )
        self._out_entry.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
        ttk.Button(out_dir_frame, text="浏览...", command=self._browse_output).pack(
            side=tk.LEFT,
        )

        # --- Output name ---
        name_frame = ttk.Frame(self)
        name_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(name_frame, text="输出文件名：").pack(side=tk.LEFT)
        self._name_entry = ttk.Entry(
            name_frame, textvariable=self.output_name, width=24,
        )
        self._name_entry.pack(side=tk.LEFT, padx=4)
        ttk.Label(name_frame, text=".pdf", foreground="gray").pack(side=tk.LEFT)

        # --- Subfolder preview ---
        self._subfolder_label = ttk.Label(self, text="", foreground="gray")
        self._subfolder_label.pack(fill=tk.X, pady=(0, 12))
        self.output_name.trace_add("write", lambda *_: self._update_preview())
        self.output_dir.trace_add("write", lambda *_: self._update_preview())
        self._update_preview()

        # --- Action button ---
        self._merge_btn = ttk.Button(
            self, text="开始合并", command=self._on_merge,
        )
        self._merge_btn.pack(pady=(0, 8))

        # --- Status ---
        self._status_var = tk.StringVar(value="就绪")
        self._status_label = ttk.Label(
            self, textvariable=self._status_var, foreground="gray",
        )
        self._status_label.pack()

    # ---------- list operations ----------

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="选择要合并的 PDF 文件",
            filetypes=[("PDF 文件", "*.pdf")],
        )
        if not paths:
            return
        for p in paths:
            if p not in self._file_paths:
                self._file_paths.append(p)
                display = Path(p).name
                self._listbox.insert(tk.END, display)
        if self._file_paths and not self.output_dir.get():
            self.output_dir.set(str(Path(self._file_paths[0]).parent))

    def _remove_selected(self):
        sel = self._listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        self._listbox.delete(idx)
        del self._file_paths[idx]

    def _move_up(self):
        sel = self._listbox.curselection()
        if not sel or sel[0] == 0:
            return
        idx = sel[0]
        self._swap(idx, idx - 1)

    def _move_down(self):
        sel = self._listbox.curselection()
        if not sel or sel[0] >= self._listbox.size() - 1:
            return
        idx = sel[0]
        self._swap(idx, idx + 1)

    def _swap(self, i, j):
        # Swap file_paths
        self._file_paths[i], self._file_paths[j] = \
            self._file_paths[j], self._file_paths[i]
        # Swap listbox display items
        text_i = self._listbox.get(i)
        text_j = self._listbox.get(j)
        self._listbox.delete(i)
        self._listbox.insert(i, text_j)
        self._listbox.delete(j)
        self._listbox.insert(j, text_i)
        self._listbox.selection_set(j)

    def _sync_paths_from_listbox(self):
        """Sync _file_paths ordering from listbox display text.

        Called when user manually drag-reorders items in the listbox.
        Since we only store filename as display, we rebuild _file_paths
        by matching display text back to full paths.
        """
        # Build a map from display name -> list of indices in _file_paths
        seen = {}
        new_order = []
        for i in range(self._listbox.size()):
            display = self._listbox.get(i)
            if display in seen:
                seen[display] += 1
            else:
                seen[display] = 0
            count = seen[display]
            # find the Nth occurrence in old _file_paths
            match_count = 0
            for fp in self._file_paths:
                if Path(fp).name == display:
                    if match_count == count:
                        new_order.append(fp)
                        break
                    match_count += 1
        self._file_paths = new_order

    # ---------- other handlers ----------

    def _browse_output(self):
        path = filedialog.askdirectory(title="选择输出目录")
        if path:
            self.output_dir.set(path)

    def _update_preview(self):
        name = self.output_name.get().strip()
        if name:
            self._subfolder_label.config(
                text=f"将输出到：{name}{constants.OUTPUT_SUFFIX_MERGE}\\",
            )
        else:
            self._subfolder_label.config(text="")

    def _get_output_path(self):
        name = self.output_name.get().strip()
        if not name:
            return None
        custom = self.output_dir.get().strip()
        if custom:
            parent = Path(custom)
        elif self._file_paths:
            parent = Path(self._file_paths[0]).parent
        else:
            messagebox.showwarning("提示", "请先添加要合并的 PDF 文件。")
            return None

        out_dir = parent / f"{name}{constants.OUTPUT_SUFFIX_MERGE}"
        out_dir.mkdir(parents=True, exist_ok=True)
        return str(out_dir / f"{name}.pdf")

    def _on_merge(self):
        self._sync_paths_from_listbox()

        if len(self._file_paths) < 2:
            messagebox.showwarning("提示", "请至少添加两个 PDF 文件。")
            return

        for fp in self._file_paths:
            if not os.path.isfile(fp):
                messagebox.showwarning("提示", f"文件不存在：\n{fp}")
                return

        out_path = self._get_output_path()
        if out_path is None:
            return

        self._merge_btn.config(state=tk.DISABLED)
        self._status_var.set("正在合并...")

        self.worker.run(
            target=pdf_operations.merge_pdfs,
            args=(self._file_paths, out_path),
            on_success=self._on_done,
            on_error=self._on_error,
        )

    def _on_done(self, output_path):
        self._status_var.set("✓ 合并完成！")
        self._merge_btn.config(state=tk.NORMAL)
        messagebox.showinfo(
            "合并完成",
            f"文件已保存到：\n{output_path}",
        )

    def _on_error(self, error_msg):
        self._status_var.set(f"✗ 错误：{error_msg}")
        self._merge_btn.config(state=tk.NORMAL)
        messagebox.showerror("错误", error_msg)
