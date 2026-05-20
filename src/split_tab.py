"""Split tab: UI for splitting PDFs by page count or page ranges."""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import pdf_operations
import constants


class SplitTab(ttk.Frame):
    def __init__(self, master, worker):
        super().__init__(master, padding=16)
        self.worker = worker
        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.split_mode = tk.StringVar(value="page_count")
        self.pages_per = tk.StringVar(value=constants.DEFAULT_PAGES_PER_SPLIT)
        self.range_input = tk.StringVar()
        self._build()

    def _build(self):
        # --- Split mode selection ---
        mode_frame = ttk.LabelFrame(self, text="拆分模式", padding=10)
        mode_frame.pack(fill=tk.X, pady=(0, 12))

        ttk.Radiobutton(
            mode_frame, text="按页数拆分（每 N 页生成一个文件）",
            variable=self.split_mode, value="page_count",
            command=self._on_mode_change,
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 30))
        ttk.Radiobutton(
            mode_frame, text="按指定页拆分（如 3-5,7,11-12）",
            variable=self.split_mode, value="ranges",
            command=self._on_mode_change,
        ).grid(row=0, column=1, sticky=tk.W)

        # --- Mode parameters ---
        param_frame = ttk.Frame(self)
        param_frame.pack(fill=tk.X, pady=(0, 12))

        # Page-count mode
        self._page_count_frame = ttk.Frame(param_frame)
        self._page_count_frame.grid(row=0, column=0, sticky=tk.W)
        ttk.Label(self._page_count_frame, text="每").pack(side=tk.LEFT)
        self._pages_per_entry = ttk.Entry(
            self._page_count_frame, textvariable=self.pages_per, width=5,
        )
        self._pages_per_entry.pack(side=tk.LEFT, padx=4)
        ttk.Label(self._page_count_frame, text="页拆分为一个文件").pack(side=tk.LEFT)

        # Ranges mode
        self._ranges_frame = ttk.Frame(param_frame)
        ttk.Label(self._ranges_frame, text="提取页码范围：").pack(side=tk.LEFT)
        self._ranges_entry = ttk.Entry(
            self._ranges_frame, textvariable=self.range_input, width=36,
        )
        self._ranges_entry.pack(side=tk.LEFT, padx=4)
        ttk.Label(
            self._ranges_frame, text="（逗号分隔，如 3-5,7,11-12）",
            foreground="gray",
        ).pack(side=tk.LEFT)

        self._on_mode_change()

        # --- Input file ---
        file_frame = ttk.Frame(self)
        file_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(file_frame, text="输入 PDF：").pack(side=tk.LEFT)
        self._input_entry = ttk.Entry(
            file_frame, textvariable=self.input_path, width=56,
        )
        self._input_entry.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
        ttk.Button(file_frame, text="浏览...", command=self._browse_input).pack(
            side=tk.LEFT,
        )

        # --- Output directory ---
        out_frame = ttk.Frame(self)
        out_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(out_frame, text="输出目录：").pack(side=tk.LEFT)
        self._out_entry = ttk.Entry(
            out_frame, textvariable=self.output_dir, width=56,
        )
        self._out_entry.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
        ttk.Button(out_frame, text="浏览...", command=self._browse_output).pack(
            side=tk.LEFT,
        )

        # --- Subfolder preview ---
        self._subfolder_label = ttk.Label(
            self, text="", foreground="gray",
        )
        self._subfolder_label.pack(fill=tk.X, pady=(0, 12))
        self.input_path.trace_add("write", lambda *_: self._update_preview())
        self.output_dir.trace_add("write", lambda *_: self._update_preview())

        # --- Action button ---
        self._split_btn = ttk.Button(
            self, text="开始拆分", command=self._on_split,
        )
        self._split_btn.pack(pady=(0, 8))

        # --- Status ---
        self._status_var = tk.StringVar(value="就绪")
        self._status_label = ttk.Label(
            self, textvariable=self._status_var, foreground="gray",
        )
        self._status_label.pack()

    # ---------- event handlers ----------

    def _on_mode_change(self):
        mode = self.split_mode.get()
        if mode == "page_count":
            self._ranges_frame.grid_remove()
            self._page_count_frame.grid()
        else:
            self._page_count_frame.grid_remove()
            self._ranges_frame.grid()

    def _browse_input(self):
        path = filedialog.askopenfilename(
            title="选择 PDF 文件",
            filetypes=[("PDF 文件", "*.pdf")],
        )
        if path:
            self.input_path.set(path)
            if not self.output_dir.get():
                self.output_dir.set(str(Path(path).parent))

    def _browse_output(self):
        path = filedialog.askdirectory(title="选择输出目录")
        if path:
            self.output_dir.set(path)

    def _update_preview(self):
        input_path = self.input_path.get().strip()
        if input_path:
            stem = Path(input_path).stem
            self._subfolder_label.config(
                text=f"将输出到：{stem}{constants.OUTPUT_SUFFIX_SPLIT}\\",
            )
        else:
            self._subfolder_label.config(text="")

    def _get_output_dir(self):
        custom = self.output_dir.get().strip()
        input_path = self.input_path.get().strip()
        if not input_path:
            return None
        stem = Path(input_path).stem
        if custom:
            parent = Path(custom)
        else:
            parent = Path(input_path).parent
        out_dir = parent / f"{stem}{constants.OUTPUT_SUFFIX_SPLIT}"
        out_dir.mkdir(parents=True, exist_ok=True)
        return str(out_dir)

    def _on_split(self):
        # Validate
        input_path = self.input_path.get().strip()
        if not input_path:
            messagebox.showwarning("提示", "请先选择输入 PDF 文件。")
            return
        if not os.path.isfile(input_path):
            messagebox.showwarning("提示", f"文件不存在：\n{input_path}")
            return

        mode = self.split_mode.get()
        if mode == "page_count":
            try:
                pages = int(self.pages_per.get().strip())
                if pages < 1:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("提示", "请输入有效的页数（大于 0 的整数）。")
                return
        else:
            range_str = self.range_input.get().strip()
            if not range_str:
                messagebox.showwarning("提示", "请输入要提取的页码范围。")
                return
            try:
                pdf_operations._parse_range_str(range_str)
            except ValueError as e:
                messagebox.showwarning("提示", f"页码范围格式错误：\n{e}")
                return

        out_dir = self._get_output_dir()
        if out_dir is None:
            return

        # Disable button and run
        self._split_btn.config(state=tk.DISABLED)
        self._status_var.set("正在拆分...")

        if mode == "page_count":
            self.worker.run(
                target=pdf_operations.split_by_page_count,
                args=(input_path, pages, out_dir),
                on_success=self._on_done,
                on_error=self._on_error,
            )
        else:
            self.worker.run(
                target=pdf_operations.split_by_ranges,
                args=(input_path, range_str, out_dir),
                on_success=self._on_done,
                on_error=self._on_error,
            )

    def _on_done(self, output_files):
        count = len(output_files)
        self._status_var.set(f"✓ 完成！共生成 {count} 个文件。")
        self._split_btn.config(state=tk.NORMAL)
        out_dir = str(Path(output_files[0]).parent) if output_files else ""
        messagebox.showinfo(
            "拆分完成",
            f"共生成 {count} 个文件。\n输出目录：{out_dir}",
        )

    def _on_error(self, error_msg):
        self._status_var.set(f"✗ 错误：{error_msg}")
        self._split_btn.config(state=tk.NORMAL)
        messagebox.showerror("错误", error_msg)
