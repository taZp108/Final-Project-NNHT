

from __future__ import annotations

import csv
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from turing.batch import (BatchCase, BatchResult, benchmark_by_input_length,
                          build_batch_report, export_batch_csv, export_batch_json,
                          export_benchmark_csv,
                          parse_input_lines, read_cases_csv, run_case)
from turing.machine import TuringMachine


class BatchTestTab(ttk.Frame):
    

    def __init__(self, master: tk.Misc, context_provider, colors: dict[str, str]) -> None:
        super().__init__(master, padding=12)
        self.context_provider = context_provider
        self.colors = colors
        self.loaded_cases: list[BatchCase] | None = None
        self.results: list[BatchResult] = []
        self.machine_name = ""
        self.worker: threading.Thread | None = None
        self.cancel_event = threading.Event()
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.running = False

        self.columnconfigure(0, weight=1)

        input_frame = ttk.Frame(self, style="Surface.TFrame", padding=10)
        input_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        input_frame.columnconfigure(0, weight=1)
        ttk.Label(input_frame, text="Input theo từng dòng",
                  style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.input_text = tk.Text(input_frame, height=5, wrap="none", font=("Consolas", 10),
                                  relief="solid", borderwidth=1, undo=True)
        self.input_text.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.input_text.bind("<<Modified>>", self._text_changed)
        input_scroll = ttk.Scrollbar(input_frame, orient="vertical", command=self.input_text.yview)
        input_scroll.grid(row=1, column=1, sticky="ns", pady=(6, 0))
        self.input_text.configure(yscrollcommand=input_scroll.set)

        controls = ttk.Frame(self, style="Surface.TFrame", padding=8)
        controls.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.load_button = ttk.Button(controls, text="Đọc CSV…", command=self._load_csv)
        self.load_button.pack(side="left")
        self.file_var = tk.StringVar(value="Chưa chọn file")
        ttk.Label(controls, textvariable=self.file_var, style="Muted.TLabel").pack(side="left", padx=8)
        self.run_button = ttk.Button(controls, text="Chạy Batch Test", command=self.start, style="Primary.TButton")
        self.run_button.pack(side="left", padx=(8, 4))
        self.stop_button = ttk.Button(controls, text="Dừng", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=4)
        self.progress = ttk.Progressbar(controls, mode="determinate", length=180)
        self.progress.pack(side="left", fill="x", expand=True, padx=10)
        self.progress_var = tk.StringVar(value="Chưa chạy")
        ttk.Label(controls, textvariable=self.progress_var, style="Muted.TLabel").pack(side="left", padx=4)
        self.export_csv_button = ttk.Button(controls, text="Xuất CSV", command=self._export_csv, state="disabled")
        self.export_csv_button.pack(side="right", padx=(4, 0))
        self.export_json_button = ttk.Button(controls, text="Xuất JSON", command=self._export_json, state="disabled")
        self.export_json_button.pack(side="right", padx=4)
        self.export_benchmark_button = ttk.Button(controls, text="Xuất Benchmark CSV",
                                                  command=self._export_benchmark_csv, state="disabled")
        self.export_benchmark_button.pack(side="right", padx=4)

        self.summary_var = tk.StringVar(value="Tổng 0   Passed 0   Failed 0   Unknown 0")
        ttk.Label(self, textvariable=self.summary_var, style="Section.TLabel").grid(row=2, column=0, sticky="nw", pady=(0, 6))

        self.pages = ttk.Notebook(self)
        self.pages.grid(row=3, column=0, sticky="nsew")
        self.rowconfigure(3, weight=1)
        result_page = ttk.Frame(self.pages, padding=(0, 4, 0, 0))
        result_page.columnconfigure(0, weight=1)
        result_page.rowconfigure(0, weight=1)
        self.pages.add(result_page, text="Kết quả")
        columns = ("name", "input", "tm", "reference", "steps", "time", "comparison")
        self.tree = ttk.Treeview(result_page, columns=columns, show="headings", selectmode="browse")
        headings = {"name": "Tên", "input": "Input", "tm": "TM", "reference": "Reference",
                    "steps": "Steps", "time": "Time (ms)", "comparison": "Comparison"}
        widths = {"name": 140, "input": 250, "tm": 100, "reference": 100,
                  "steps": 90, "time": 100, "comparison": 120}
        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], minwidth=70,
                             anchor="w" if column in {"name", "input"} else "center", stretch=True)
        vertical = ttk.Scrollbar(result_page, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(result_page, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.tag_configure("MISMATCH", foreground=colors.get("red", "#B91C1C"))
        self.tree.tag_configure("UNKNOWN", foreground=colors.get("amber", "#B45309"))
        self.tree.tag_configure("ERROR", foreground=colors.get("red", "#B91C1C"))
        self.tree.bind("<<TreeviewSelect>>", self._show_detail)
        self.detail_var = tk.StringVar(value="Chọn một dòng để xem chi tiết.")
        ttk.Label(result_page, textvariable=self.detail_var, style="Muted.TLabel", wraplength=1000,
                  justify="left").grid(row=2, column=0, columnspan=2, sticky="ew", pady=(7, 0))

        benchmark_page = ttk.Frame(self.pages, padding=(0, 4, 0, 0))
        benchmark_page.columnconfigure(0, weight=1)
        benchmark_page.rowconfigure(0, weight=1)
        self.pages.add(benchmark_page, text="Benchmark")
        bench_cols = ("length", "cases", "steps", "time", "states", "transitions", "tape")
        self.benchmark_tree = ttk.Treeview(benchmark_page, columns=bench_cols, show="headings")
        bench_titles = ("Input length", "Cases", "Avg steps", "Avg time (ms)",
                        "Visited states", "Used transitions", "Tape cells")
        for key, title in zip(bench_cols, bench_titles):
            self.benchmark_tree.heading(key, text=title)
            self.benchmark_tree.column(key, width=145, anchor="center")
        bench_scroll = ttk.Scrollbar(benchmark_page, orient="vertical", command=self.benchmark_tree.yview)
        self.benchmark_tree.configure(yscrollcommand=bench_scroll.set)
        self.benchmark_tree.grid(row=0, column=0, sticky="nsew")
        bench_scroll.grid(row=0, column=1, sticky="ns")

    def _text_changed(self, _event=None) -> None:
        if self.input_text.edit_modified():
            self.loaded_cases = None
            self.file_var.set("Input nhập trực tiếp")
            self.input_text.edit_modified(False)

    def _load_csv(self) -> None:
        path = filedialog.askopenfilename(title="Đọc danh sách input CSV",
                                         filetypes=(("CSV", "*.csv"), ("All files", "*.*")))
        if not path:
            return
        try:
            with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
                cases = read_cases_csv(stream)
        except (OSError, UnicodeError, csv.Error, ValueError) as error:
            messagebox.showerror("CSV không hợp lệ", str(error), parent=self)
            return
        self.loaded_cases = cases
        self.file_var.set(f"{Path(path).name} · {len(cases)} dòng")

    def start(self) -> None:
        if self.running:
            return
        try:
            machine, machine_name, machine_key, step_limit = self.context_provider()
            if machine is None:
                raise ValueError("Chưa nạp máy Turing.")
            if step_limit < 1:
                raise ValueError("Giới hạn bước phải lớn hơn 0.")
        except (TypeError, ValueError) as error:
            messagebox.showwarning("Chưa thể chạy Batch Test", str(error), parent=self)
            return
        cases = self.loaded_cases if self.loaded_cases is not None else parse_input_lines(
            self.input_text.get("1.0", "end-1c"))
        if not cases:
            messagebox.showinfo("Không có dữ liệu", "CSV không chứa trường hợp nào.", parent=self)
            return
        self.machine_name = machine_name
        self.results.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for item in self.benchmark_tree.get_children():
            self.benchmark_tree.delete(item)
        self.detail_var.set("Đang chạy batch…")
        self.progress.configure(maximum=len(cases), value=0)
        self.progress_var.set(f"0 / {len(cases)}")
        self.cancel_event.clear()
        self.running = True
        self.run_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.export_csv_button.configure(state="disabled")
        self.export_json_button.configure(state="disabled")
        self.export_benchmark_button.configure(state="disabled")

        def worker() -> None:
            try:
                for index, case in enumerate(cases, 1):
                    if self.cancel_event.is_set():
                        break
                    result = run_case(machine, case, step_limit, machine_key, self.cancel_event)
                    self.events.put(("result", (result, index)))
                    if result.comparison == "CANCELLED":
                        break
                self.events.put(("done", None))
            except Exception as error:
                self.events.put(("fatal", str(error)))

        self.worker = threading.Thread(target=worker, daemon=True, name="TuringBatchWorker")
        self.worker.start()
        self.after(50, self._poll_events)

    def stop(self) -> None:
        if self.running:
            self.cancel_event.set()
            self.stop_button.configure(state="disabled")
            self.progress_var.set("Đang dừng sau bước hiện tại…")

    def _poll_events(self) -> None:
        finished = False
        while True:
            try:
                kind, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "result":
                result, index = payload
                self.results.append(result)
                self._insert_result(result)
                self.progress.configure(value=index)
                self.progress_var.set(f"{index} / {int(self.progress.cget('maximum'))}")
                self._update_summary()
            elif kind == "done":
                finished = True
            elif kind == "fatal":
                finished = True
                messagebox.showerror("Batch Test gặp lỗi", str(payload), parent=self)
        if finished:
            self.running = False
            self.run_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.progress_var.set(f"Đã chạy {len(self.results)} trường hợp" + (" · đã dừng" if self.cancel_event.is_set() else " · hoàn tất"))
            self.export_csv_button.configure(state="normal" if self.results else "disabled")
            self.export_json_button.configure(state="normal" if self.results else "disabled")
            self.export_benchmark_button.configure(state="normal" if self.results else "disabled")
            self._update_benchmark()
        elif self.running:
            self.after(50, self._poll_events)

    def _insert_result(self, result: BatchResult) -> None:
        tag = result.comparison if result.comparison in {"MISMATCH", "UNKNOWN", "ERROR"} else ""
        self.tree.insert("", "end", iid=str(len(self.results) - 1),
                         values=(result.name, result.input, result.tm_status, result.reference_status,
                                 result.steps, f"{result.time_ms:.4f}", result.comparison), tags=(tag,))

    def _show_detail(self, _event=None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        result = self.results[int(selection[0])]
        parts = [f"{result.name} · input={result.input!r}",
                 f"TM={result.tm_status} · reference={result.reference_status} · comparison={result.comparison}",
                 f"Steps={result.steps} · {result.time_ms:.4f} ms · visited states={result.visited_states} · transitions={result.used_transitions} · tape cells={result.tape_cells}",
                 f"Output={result.output!r}"]
        if result.error:
            parts.append(f"Error: {result.error}")
        self.detail_var.set("\n".join(parts))

    def _update_summary(self) -> None:
        counts = {key: sum(result.comparison == key for result in self.results)
                  for key in ("MATCH", "MISMATCH", "UNKNOWN", "N/A", "ERROR", "CANCELLED")}
        self.summary_var.set(f"Tổng {len(self.results)}   Passed {counts['MATCH']}   Failed {counts['MISMATCH'] + counts['ERROR']}   Unknown {counts['UNKNOWN']}")

    def _update_benchmark(self) -> None:
        for item in self.benchmark_tree.get_children():
            self.benchmark_tree.delete(item)
        for row in benchmark_by_input_length(self.results):
            self.benchmark_tree.insert("", "end", values=(row["input_length"], row["cases"], row["avg_steps"],
                                   row["avg_time_ms"], row["avg_visited_states"],
                                   row["avg_used_transitions"], row["avg_tape_cells"]))

    def _report(self):
        return build_batch_report(self.machine_name, self.results)

    def _export_csv(self) -> None:
        self._export("csv")

    def _export_json(self) -> None:
        self._export("json")

    def _export_benchmark_csv(self) -> None:
        if not self.results:
            return
        path = filedialog.asksaveasfilename(title="Xuất Benchmark CSV",
            defaultextension=".csv", initialfile="benchmark.csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")))
        if not path:
            return
        try:
            export_benchmark_csv(self.machine_name, self.results, path)
        except (OSError, TypeError, ValueError) as error:
            messagebox.showerror("Không thể xuất benchmark", str(error), parent=self)
            return
        messagebox.showinfo("Đã xuất benchmark", f"Đã lưu: {path}", parent=self)

    def _export(self, kind: str) -> None:
        if not self.results:
            return
        path = filedialog.asksaveasfilename(title=f"Xuất Batch Report {kind.upper()}",
            defaultextension=f".{kind}", initialfile=f"batch_report.{kind}",
            filetypes=((f"{kind.upper()} files", f"*.{kind}"), ("All files", "*.*")))
        if not path:
            return
        try:
            exporter = export_batch_csv if kind == "csv" else export_batch_json
            exporter(self._report(), path)
        except (OSError, TypeError, ValueError) as error:
            messagebox.showerror("Không thể xuất báo cáo", str(error), parent=self)
            return
        messagebox.showinfo("Đã xuất báo cáo", f"Đã lưu: {path}", parent=self)
