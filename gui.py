
"""Giao diện mô phỏng máy Turing bằng Tkinter."""

import queue
import threading
import math
import time
import unittest

import tkinter as tk

from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox

from pathlib import Path
from typing import Any

from turing.machine import (
    TuringMachine,
    Simulation,
    Status,
    StatusValue,
    StepRecord
)

from turing.jff_loader import (
    load_jff,
    JffLoadError
)

from turing.reference import (
    reference_m1,
    reference_m2
)

from turing.stats import (
    export_history_csv,
    compare_with_reference
)
from ui.batch_test import BatchTestTab
from turing.visualizer_widgets import TransactionVisualizer, BookingVisualizer
from ui.state_diagram import StateDiagram






BASE_DIR = Path(__file__).resolve().parent

MACHINES_DIR = BASE_DIR / "machines"

TESTS_DIR = BASE_DIR / "tests"

DEFAULT_STEP_LIMIT = 100000

DEFAULT_INTERVAL_MS = 100

MIN_INTERVAL_MS = 1

MAX_INTERVAL_MS = 1000

CELL_WIDTH = 52

CELL_HEIGHT = 48

TAPE_TOP = 35

TAPE_VIEW_MARGIN = 3

MAX_FULL_TAPE_CELLS = 500

QUEUE_POLL_INTERVAL_MS = 25

BLINK_INTERVAL_MS = 33

MARKER_SYMBOLS = frozenset({
    "z", "a", "b", "c", "d",
    "i", "j", "k", "s", "t"
})

MACHINE_OPTIONS = (
    "M1",
    "M2",
    "Sample Adder"
)

MACHINE_KEYS = {"M1": "m1", "M2": "m2", "Sample Adder": "sample_adder"}
MACHINE_LABELS = {value: key for key, value in MACHINE_KEYS.items()}

COLORS = {
    "app": "#F3F5F9", "surface": "#FFFFFF", "subtle": "#F8FAFC",
    "ink": "#172033", "secondary": "#64748B", "muted": "#94A3B8",
    "border": "#E2E8F0", "blue": "#2563EB", "blue_hover": "#1D4ED8",
    "blue_light": "#EFF6FF", "green": "#15803D", "red": "#B91C1C",
    "amber": "#B45309",
}

STATUS_COLORS = {
    Status.ACCEPT: "#16803C",
    Status.REJECT: "#DC2626",
    Status.UNKNOWN: "#D97706",
    Status.RUNNING: "#2563EB"
}






class TuringSimulatorApp(tk.Tk):
    """Ứng dụng desktop mô phỏng máy Turing."""

    def __init__(self) -> None:
        """Khởi tạo cửa sổ và toàn bộ thành phần giao diện."""
        super().__init__()

        self.title(
            "Turing Machine Simulator | Formal Languages"
        )

        self.geometry("1440x940")

        self.minsize(1100, 700)

        self.protocol(
            "WM_DELETE_WINDOW",
            self._on_close
        )

        
        
        

        self.tm: TuringMachine | None = None

        self.simulation: Simulation | None = None

        self.machine_path: Path | None = None

        self.machine_key: str = ""

        self.session_input: str = ""

        self.session_limit: int = DEFAULT_STEP_LIMIT

        self.has_started: bool = False

        self.history_records: list[StepRecord] = []

        
        
        

        self.worker: threading.Thread | None = None

        self.worker_stop = threading.Event()

        self.worker_resume = threading.Event()

        self.worker_resume.set()

        self.run_active: bool = False

        self.run_interval_ms: int = DEFAULT_INTERVAL_MS

        self.event_queue: queue.Queue[tuple[Any, ...]] = (
            queue.Queue()
        )

        self.comparison_thread: threading.Thread | None = None

        self.test_thread: threading.Thread | None = None

        
        
        

        self.closing: bool = False

        self.blink_on: bool = True

        self.blink_after_id: str | None = None

        self.poll_after_id: str | None = None

        self.last_snapshot: dict[str, object] | None = None

        self.last_tape_data: tuple[int, int, str] | None = None

        
        
        

        self.machine_var = tk.StringVar(value="Sample Adder")

        self.input_var = tk.StringVar(value="1011")

        self.limit_var = tk.StringVar(
            value=str(DEFAULT_STEP_LIMIT)
        )

        self.speed_var = tk.DoubleVar(
            value=DEFAULT_INTERVAL_MS
        )

        self.speed_label_var = tk.StringVar(
            value=f"{DEFAULT_INTERVAL_MS} ms"
        )

        self.state_var = tk.StringVar(
            value="Chưa chạy"
        )

        self.steps_var = tk.StringVar(
            value="0"
        )

        self.head_var = tk.StringVar(
            value="0"
        )

        self.transition_var = tk.StringVar(value="Chưa có")

        self.outcome_var = tk.StringVar(
            value="Chưa chạy"
        )

        self.machine_info_var = tk.StringVar(
            value="Chưa nạp máy Turing."
        )

        self.validation_var = tk.StringVar(
            value=""
        )

        self.comparison_var = tk.StringVar(
            value=""
        )

        self.status_bar_var = tk.StringVar(
            value="Sẵn sàng."
        )

        self.show_full_tape_var = tk.BooleanVar(
            value=False
        )

        
        
        

        self._setup_style()

        self._build_interface()

        self._bind_shortcuts()

        
        self._load_machine_by_name(
            "sample_adder",
            show_error=False
        )

        
        self._schedule_queue_poll()

        
        self._schedule_blink()

    
    
    

    def _setup_style(self) -> None:
        """Thiết lập kiểu hiển thị cho các widget."""

        style = ttk.Style(self)

        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure(".", font=("Segoe UI", 10), foreground=COLORS["ink"], background=COLORS["app"])
        style.configure("TFrame", background=COLORS["app"])
        style.configure("Surface.TFrame", background=COLORS["surface"])
        style.configure("Subtle.TFrame", background=COLORS["subtle"])
        style.configure("TLabel", background=COLORS["app"], foreground=COLORS["ink"])
        style.configure("Surface.TLabel", background=COLORS["surface"], foreground=COLORS["ink"])
        style.configure("Muted.TLabel", background=COLORS["surface"], foreground=COLORS["secondary"])
        style.configure("Eyebrow.TLabel", font=("Segoe UI", 9, "bold"), foreground=COLORS["secondary"])
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground=COLORS["ink"])
        style.configure("Subtitle.TLabel", font=("Segoe UI", 9), foreground=COLORS["secondary"])
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"), background=COLORS["surface"])
        style.configure("State.TLabel", font=("Consolas", 18, "bold"), background=COLORS["surface"], foreground=COLORS["ink"])
        style.configure("Outcome.TLabel", font=("Segoe UI", 10, "bold"), background=COLORS["surface"])
        style.configure("Metric.TLabel", font=("Segoe UI", 18, "bold"), background=COLORS["surface"], foreground=COLORS["ink"])
        style.configure("MetricName.TLabel", font=("Segoe UI", 9), background=COLORS["surface"], foreground=COLORS["secondary"])
        style.configure("TButton", padding=(12, 7), font=("Segoe UI", 10))
        style.configure("Primary.TButton", padding=(16, 7), font=("Segoe UI", 10, "bold"), foreground="#FFFFFF", background=COLORS["blue"])
        style.map("Primary.TButton", background=[("active", COLORS["blue_hover"]), ("disabled", "#BFDBFE")], foreground=[("disabled", "#FFFFFF")])
        style.configure("TEntry", padding=(8, 7), fieldbackground=COLORS["surface"])
        style.configure("TCombobox", padding=(7, 6), fieldbackground=COLORS["surface"])
        style.configure("TCheckbutton", background=COLORS["surface"])
        style.configure("TScale", background=COLORS["surface"])
        style.configure("Invalid.TEntry", fieldbackground="#FEF2F2", foreground=COLORS["red"])
        style.configure("Valid.TEntry", fieldbackground=COLORS["surface"], foreground=COLORS["ink"])
        style.configure("Treeview", rowheight=25, font=("Consolas", 10), background=COLORS["surface"], foreground=COLORS["ink"], fieldbackground=COLORS["surface"])
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background=COLORS["subtle"], foreground=COLORS["secondary"], padding=(8, 8))
        style.map("Treeview", background=[("selected", COLORS["blue_light"])], foreground=[("selected", COLORS["ink"])])

    
    
    

    def _build_interface(self) -> None:
        
        self.configure(background=COLORS["app"])
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1, minsize=500)

        self.header_frame = ttk.Frame(self, style="Surface.TFrame", padding=(18, 12))
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        self.header_frame.columnconfigure(0, weight=1)
        self.header_frame.columnconfigure(2, weight=1)
        ttk.Label(self.header_frame, text="Turing Machine", style="Title.TLabel", anchor="center", justify="center").grid(row=0, column=1, sticky="ew")

        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        self.simulation_tab = ttk.Frame(self.notebook, padding=(0, 8, 0, 0))
        self.simulation_tab.columnconfigure(0, weight=1)
        self.simulation_tab.rowconfigure(1, weight=1, minsize=350)
        self.simulation_tab.rowconfigure(2, weight=0, minsize=145)
        self.notebook.add(self.simulation_tab, text="Mô phỏng")

        self.top_frame = ttk.Frame(self.simulation_tab, style="Surface.TFrame", padding=(18, 12))
        self.top_frame.grid(row=0, column=0, sticky="ew", padx=16, pady=(0, 8))
        self.top_frame.columnconfigure(0, weight=1)
        self._build_machine_controls()
        self._build_input_controls()
        self._build_action_controls()

        self.mid_frame = ttk.Frame(self.simulation_tab)
        self.mid_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        self.mid_frame.columnconfigure(0, weight=3)
        self.mid_frame.columnconfigure(1, weight=1, minsize=320)
        self.mid_frame.rowconfigure(0, weight=1)
        self._build_tape_panel()
        self._build_info_panel()

        self.bottom_frame = ttk.Frame(self.simulation_tab, style="Surface.TFrame", padding=(14, 10))
        self.bottom_frame.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 8))
        self.bottom_frame.columnconfigure(0, weight=1)
        self.bottom_frame.rowconfigure(1, weight=1)
        self._build_history_panel()

        self.transaction_tab = TransactionVisualizer(self.notebook, COLORS)
        self.booking_tab = BookingVisualizer(self.notebook, COLORS)
        self.diagram_tab = StateDiagram(self.notebook)
        self.batch_tab = BatchTestTab(self.notebook, self._batch_context, COLORS)
        self.notebook.add(self.batch_tab, text="Batch Test")

    def _batch_context(self) -> tuple[TuringMachine | None, str, str, int]:
        
        try:
            step_limit = int(self.limit_var.get())
        except (TypeError, ValueError) as error:
            raise ValueError("Giới hạn bước phải là số nguyên.") from error
        machine_name = self.machine_path.stem if self.machine_path else self.machine_key or "Turing Machine"
        return self.tm, machine_name, self.machine_key, step_limit

    def _sync_visualizer_tabs(self, machine_key: str) -> None:
        
        for page in (self.diagram_tab, self.transaction_tab, self.booking_tab):
            if str(page) in self.notebook.tabs():
                self.notebook.forget(page)
        if machine_key:
            self.notebook.add(self.diagram_tab, text="Sơ đồ")
        if machine_key == "m1":
            self.notebook.add(self.transaction_tab, text="Giao dịch")
        elif machine_key == "m2":
            self.notebook.add(self.booking_tab, text="Lịch phòng")
        self.notebook.select(self.simulation_tab)

    def _classify_machine(self, path: Path, machine: TuringMachine) -> str:
        
        stem = path.stem.lower()
        if stem == "m1" or (len(machine.states) == 58 and len(machine.transitions) == 228 and machine.start_state == "c0"):
            return "m1"
        if stem == "m2" or (len(machine.states) == 61 and len(machine.transitions) == 276 and machine.start_state == "B0"):
            return "m2"
        return stem

    def _update_visualizers(self) -> None:
        
        value = self.input_var.get()
        self.transaction_tab.update_input(value)
        self.booking_tab.update_input(value)
    def _build_machine_controls(self) -> None:
        """Tạo khu vực chọn và nạp máy."""

        frame = ttk.Frame(self.top_frame, style="Surface.TFrame")

        frame.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        frame.columnconfigure(1, weight=1)

        ttk.Label(
            frame,
            text="Máy",
            style="Section.TLabel"
        ).grid(
            row=0,
            column=0,
            padx=(0, 8)
        )

        self.machine_combo = ttk.Combobox(
            frame,
            textvariable=self.machine_var,
            values=MACHINE_OPTIONS,
            state="readonly",
            width=18
        )

        self.machine_combo.grid(
            row=0,
            column=1,
            sticky="w",
            ipady=2,
        )

        self.machine_combo.bind(
            "<<ComboboxSelected>>",
            self._on_machine_selected
        )

        ttk.Button(
            frame,
            text="Mở JFF",
            command=self._on_open_file
        ).grid(
            row=0,
            column=2,
            padx=(12, 8),
            ipady=2,
        )

        self.machine_name_label = ttk.Label(
            frame,
            text="Máy chưa được nạp.",
            style="Muted.TLabel"
        )

        self.machine_name_label.grid(
            row=0,
            column=3,
            padx=(8, 2),
            sticky="e",
        )

    
    
    

    def _build_input_controls(self) -> None:
        """Tạo khu vực nhập input và step limit."""

        frame = ttk.Frame(self.top_frame, style="Surface.TFrame")

        frame.grid(
            row=1,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(3, 4)
        )

        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(3, minsize=90)

        ttk.Label(
            frame,
            text="Input:",
            style="Section.TLabel"
        ).grid(
            row=0,
            column=0,
            padx=(0, 8)
        )

        self.input_entry = ttk.Entry(
            frame,
            textvariable=self.input_var,
            style="Valid.TEntry"
        )

        self.input_entry.grid(
            row=0,
            column=1,
            sticky="ew"
        )

        self.input_var.trace_add(
            "write",
            self._on_input_changed
        )

        ttk.Label(
            frame,
            text="Giới hạn bước",
            style="Section.TLabel"
        ).grid(
            row=0,
            column=2,
            padx=(14, 6)
        )

        self.limit_entry = ttk.Entry(
            frame,
            textvariable=self.limit_var,
            width=9
        )

        self.limit_entry.grid(
            row=0,
            column=3
        )

        self.limit_var.trace_add(
            "write",
            self._on_limit_changed
        )

        self.validation_label = ttk.Label(
            frame,
            textvariable=self.validation_var,
            foreground=COLORS["red"],
            style="Surface.TLabel"
        )

        self.validation_label.grid(
            row=1,
            column=1,
            sticky="w",
            pady=(3, 0)
        )

    
    
    

    def _build_action_controls(self) -> None:
        """Tạo các nút điều khiển và thanh tốc độ."""

        frame = ttk.Frame(self.top_frame, style="Surface.TFrame")

        frame.grid(
            row=2,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(6, 0)
        )

        self.step_button = ttk.Button(
            frame,
            text="Step",
            command=self._on_step
        )

        self.step_button.pack(
            side="left",
            padx=(0, 5)
        )

        self.run_button = ttk.Button(
            frame,
            text="Run",
            command=self._on_run
        )

        self.run_button.pack(
            side="left",
            padx=5
        )

        self.pause_button = ttk.Button(
            frame,
            text="Pause",
            command=self._on_pause,
            state="disabled"
        )

        self.pause_button.pack(
            side="left",
            padx=5
        )

        self.reset_button = ttk.Button(
            frame,
            text="Reset",
            command=self._on_reset
        )

        self.reset_button.pack(
            side="left",
            padx=5
        )

        ttk.Separator(
            frame,
            orient="vertical"
        ).pack(
            side="left",
            fill="y",
            padx=10
        )

        ttk.Label(
            frame,
            text="Tốc độ",
            style="Muted.TLabel"
        ).pack(
            side="left",
            padx=4
        )

        self.speed_scale = ttk.Scale(
            frame,
            from_=MIN_INTERVAL_MS,
            to=MAX_INTERVAL_MS,
            orient="horizontal",
            variable=self.speed_var,
            command=self._on_speed_changed,
            length=145
        )

        self.speed_scale.pack(
            side="left",
            padx=5
        )

        self.speed_label = ttk.Label(
            frame,
            textvariable=self.speed_label_var,
            width=9
        )

        self.speed_label.pack(
            side="left"
        )

        ttk.Checkbutton(
            frame,
            text="Băng đầy đủ",
            variable=self.show_full_tape_var,
            command=self._on_tape_mode_changed
        ).pack(
            side="left",
            padx=12
        )

        self.compare_button = ttk.Button(
            frame,
            text="Đối chiếu",
            command=self._on_compare
        )

        self.compare_button.pack(
            side="right",
            padx=5
        )

        self.test_button = ttk.Button(
            frame,
            text="Kiểm thử",
            command=self._on_run_tests
        )

        

    
    
    

    def _build_tape_panel(self) -> None:
        """Tape workspace nổi bật, kèm trạng thái và chuyển tiếp gần nhất."""
        self.tape_frame = ttk.Frame(self.mid_frame, style="Surface.TFrame", padding=10)
        self.tape_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.tape_frame.columnconfigure(0, weight=1)
        self.tape_frame.rowconfigure(1, weight=1, minsize=112)
        title_row = ttk.Frame(self.tape_frame, style="Surface.TFrame")
        title_row.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        title_row.columnconfigure(0, weight=1)
        ttk.Label(title_row, text="Tape", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.tape_canvas = tk.Canvas(self.tape_frame, height=112, background=COLORS["subtle"], highlightthickness=1, highlightbackground=COLORS["border"])
        self.tape_canvas.grid(row=1, column=0, sticky="nsew")
        self.tape_canvas.bind("<Configure>", self._on_tape_canvas_resize)

        info_frame = tk.Frame(self.tape_frame, background=COLORS["subtle"], highlightthickness=1, highlightbackground=COLORS["border"], padx=10, pady=5)
        info_frame.grid(row=3, column=0, sticky="ew", pady=(8, 2))
        info_frame.columnconfigure(0, weight=2)
        info_frame.columnconfigure(1, weight=1)
        info_frame.columnconfigure(2, weight=1)
        info_frame.columnconfigure(3, weight=1)
        for col, label, variable, prominent in (
            (0, "State", self.state_var, True),
            (1, "Steps", self.steps_var, False),
            (2, "Head", self.head_var, False),
            (3, "Status", self.outcome_var, False),
        ):
            group = tk.Frame(info_frame, background=COLORS["subtle"])
            group.grid(row=0, column=col, sticky="w" if col < 3 else "e", padx=(0, 8) if col < 3 else (8, 0))
            tk.Label(group, text=label, font=("Segoe UI", 9), background=COLORS["subtle"], foreground=COLORS["secondary"]).pack(anchor="w")
            font = ("Consolas", 15 if prominent else 11, "bold") if col != 3 else ("Segoe UI", 10, "bold")
            value_label = tk.Label(group, textvariable=variable, font=font, background=COLORS["subtle"], foreground=COLORS["ink"] if col != 3 else COLORS["secondary"])
            value_label.pack(anchor="w")
            if col == 0:
                self.state_label = value_label
            elif col == 3:
                self.outcome_label = value_label
        ttk.Label(self.tape_frame, text="Last transition", style="MetricName.TLabel").grid(row=4, column=0, sticky="w", pady=(5, 2))
        self.transition_label = tk.Label(self.tape_frame, textvariable=self.transition_var, font=("Consolas", 10), foreground=COLORS["ink"], background=COLORS["subtle"], padx=9, pady=4, anchor="w", highlightthickness=1, highlightbackground=COLORS["border"])
        self.transition_label.grid(row=5, column=0, sticky="ew")
        self.comparison_label = ttk.Label(self.tape_frame, textvariable=self.comparison_var, wraplength=850, justify="left", style="Muted.TLabel")
        self.comparison_label.grid(row=6, column=0, sticky="w", pady=(7, 0))

    
    
    

    def _build_info_panel(self) -> None:
        """Hiển thị thông tin máy gọn trong một khung cố định."""
        self.info_frame = ttk.Frame(self.mid_frame, style="Surface.TFrame", padding=12)
        self.info_frame.grid(row=0, column=1, sticky="nsew")
        self.info_frame.columnconfigure(0, weight=1)

        heading = ttk.Frame(self.info_frame, style="Surface.TFrame")
        heading.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.machine_mark = tk.Canvas(heading, width=34, height=26, background=COLORS["surface"], highlightthickness=0, borderwidth=0)
        self.machine_mark.pack(side="left", padx=(0, 8))
        self._draw_machine_mark()
        ttk.Label(heading, text="Machine", style="Section.TLabel").pack(side="left", anchor="center")

        details = ttk.Frame(self.info_frame, style="Surface.TFrame")
        details.grid(row=1, column=0, sticky="new")
        details.columnconfigure(0, weight=1)

        metrics = tk.Frame(details, background=COLORS["subtle"], highlightthickness=1, highlightbackground=COLORS["border"], padx=10, pady=6)
        metrics.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        for col in (0, 1):
            metrics.columnconfigure(col, weight=1)
        self.info_states_var = tk.StringVar(value="—")
        self.info_transitions_var = tk.StringVar(value="—")
        for col, title, variable in ((0, "States", self.info_states_var), (1, "Transitions", self.info_transitions_var)):
            block = tk.Frame(metrics, background=COLORS["subtle"])
            block.grid(row=0, column=col, sticky="w", padx=(0, 8) if col == 0 else (12, 0))
            tk.Label(block, textvariable=variable, font=("Segoe UI", 20, "bold"), background=COLORS["subtle"], foreground=COLORS["ink"]).pack(anchor="w")
            tk.Label(block, text=title, font=("Segoe UI", 9), background=COLORS["subtle"], foreground=COLORS["secondary"]).pack(anchor="w")
        tk.Frame(metrics, width=1, background=COLORS["border"]).place(relx=0.5, rely=0.12, relheight=0.76)

        self.info_sigma_var = tk.StringVar(value="—")
        self.info_gamma_var = tk.StringVar(value="—")
        for row, (label, variable) in enumerate((("Σ", self.info_sigma_var), ("Γ", self.info_gamma_var)), start=1):
            group = tk.Frame(details, background=COLORS["surface"], highlightthickness=1, highlightbackground=COLORS["border"], padx=8, pady=5)
            group.grid(row=row, column=0, sticky="ew", pady=(0, 6))
            tk.Label(group, text=label, font=("Segoe UI", 9, "bold"), background=COLORS["surface"], foreground=COLORS["secondary"]).pack(anchor="w")
            tk.Label(group, textvariable=variable, font=("Consolas", 9), background=COLORS["surface"], foreground=COLORS["ink"], justify="left", anchor="w", wraplength=245).pack(fill="x", anchor="w", pady=(2, 0))

        self.info_start_var = tk.StringVar(value="—")
        self.info_accept_var = tk.StringVar(value="—")
        self.info_blank_var = tk.StringVar(value="—")
        metadata = tk.Frame(details, background=COLORS["subtle"], highlightthickness=1, highlightbackground=COLORS["border"], padx=7, pady=6)
        metadata.grid(row=3, column=0, sticky="ew")
        for col in range(3):
            metadata.columnconfigure(col, weight=1)
        for col, (label, variable) in enumerate((("Start", self.info_start_var), ("Final", self.info_accept_var), ("Blank", self.info_blank_var))):
            block = tk.Frame(metadata, background=COLORS["subtle"])
            block.grid(row=0, column=col, sticky="nw", padx=(0, 5))
            tk.Label(block, text=label, font=("Segoe UI", 8), background=COLORS["subtle"], foreground=COLORS["secondary"]).pack(anchor="w")
            tk.Label(block, textvariable=variable, font=("Consolas", 9, "bold"), background=COLORS["subtle"], foreground=COLORS["ink"], wraplength=82).pack(anchor="w", pady=(2, 0))

    def _draw_machine_mark(self) -> None:
        """Vẽ ký hiệu nhỏ cho trạng thái và cung chuyển tiếp."""
        canvas = self.machine_mark
        canvas.delete("all")
        nodes = ((5, 13), (17, 6), (29, 18))
        canvas.create_line(8, 11, 13, 8, fill=COLORS["secondary"], width=1, arrow=tk.LAST)
        canvas.create_line(20, 8, 25, 15, fill=COLORS["secondary"], width=1, arrow=tk.LAST)
        for index, (x, y) in enumerate(nodes):
            radius = 3
            canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill=COLORS["blue_light"] if index == 1 else COLORS["surface"], outline=COLORS["secondary"], width=1)

    def _on_tape_canvas_resize(self, _event: tk.Event) -> None:
        """Giữ dải băng và đầu đọc bố trí cân đối khi đổi kích thước."""
        if self.last_snapshot is not None:
            self._render_tape(self.last_snapshot, self.last_tape_data)

    
    
    

    def _build_history_panel(self) -> None:
        """Tạo bảng lịch sử thực hiện chuyển tiếp."""

        toolbar = ttk.Frame(self.bottom_frame, style="Surface.TFrame")

        toolbar.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 8)
        )

        ttk.Label(
            toolbar,
            text="History",
            style="Section.TLabel"
        ).pack(
            side="left"
        )

        self.history_count_var = tk.StringVar(value="0 bước")
        ttk.Label(toolbar, textvariable=self.history_count_var, style="Muted.TLabel").pack(side="right", padx=(0, 10))
        self.export_button = ttk.Button(toolbar, text="Xuất CSV", command=self._on_export_log)
        self.export_button.pack(side="right")

        columns = (
            "step",
            "state",
            "read",
            "write",
            "move",
            "head"
        )

        self.history_tree = ttk.Treeview(
            self.bottom_frame,
            columns=columns,
            show="headings",
            height=4
        )

        headings = {
            "step": "Step",
            "state": "State",
            "read": "Read",
            "write": "Write",
            "move": "Move",
            "head": "Head"
        }

        widths = {
            "step": 90,
            "state": 180,
            "read": 100,
            "write": 100,
            "move": 100,
            "head": 100
        }

        for column in columns:

            self.history_tree.heading(
                column,
                text=headings[column]
            )

            self.history_tree.column(
                column,
                width=widths[column],
                anchor="w" if column in {"step", "state"} else "center"
            )

        self.history_tree.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        scrollbar = ttk.Scrollbar(
            self.bottom_frame,
            orient="vertical",
            command=self.history_tree.yview
        )

        scrollbar.grid(
            row=1,
            column=1,
            sticky="ns"
        )

        self.history_tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.bottom_frame.columnconfigure(0, weight=1)

    
    
    

    def _bind_shortcuts(self) -> None:
        """Đăng ký các phím tắt."""

        self.bind(
            "<space>",
            lambda event: self._on_step()
        )

        self.bind(
            "<F5>",
            lambda event: self._on_run()
        )

        self.bind(
            "<Escape>",
            lambda event: self._on_pause()
        )

        self.bind(
            "<Control-r>",
            lambda event: self._on_reset()
        )

    
    
    

    def _on_machine_selected(
        self,
        event: tk.Event | None = None
    ) -> None:
        """Xử lý khi người dùng chọn máy từ combobox."""

        machine_name = MACHINE_KEYS.get(self.machine_var.get(), self.machine_var.get())

        self._load_machine_by_name(
            machine_name,
            show_error=True
        )

    def _load_machine_by_name(
        self,
        machine_name: str,
        show_error: bool = True
    ) -> None:
        """Nạp máy có sẵn trong thư mục machines."""

        path = MACHINES_DIR / f"{machine_name}.jff"

        if not path.exists():

            self._stop_worker()

            self.tm = None
            self.simulation = None
            self.machine_path = None
            self.machine_key = ""

            self._sync_visualizer_tabs("")
            self.diagram_tab.set_machine(None)

            self._clear_history_display()

            self.machine_name_label.configure(
                text=f"Không tìm thấy {path.name}",
                foreground="#DC2626"
            )

            self.machine_info_var.set(
                f"Không tìm thấy file:\n{path}\n\n"
                "Hãy chạy:\n"
                "python tools/build_machines.py --out machines/\n\n"
                "M1 và M2 cần bảng chuyển tiếp thật."
            )

            self.validation_var.set(
                "Chưa có máy Turing được nạp."
            )

            self._update_controls()

            if show_error:
                messagebox.showerror(
                    "Không tìm thấy máy",
                    f"Không tìm thấy file:\n{path}"
                )

            return

        self._load_machine_file(
            path,
            show_error=show_error
        )

    def _on_open_file(self) -> None:
        """Mở hộp thoại chọn file .jff."""

        path = filedialog.askopenfilename(
            title="Chọn file máy Turing JFLAP",
            initialdir=str(MACHINES_DIR),
            filetypes=[
                ("JFLAP files", "*.jff"),
                ("All files", "*.*")
            ]
        )

        if not path:
            return

        self._load_machine_file(
            Path(path),
            show_error=True,
        )

    def _load_machine_file(
        self,
        path: Path,
        show_error: bool = True,
    ) -> None:
        """Nạp và kiểm tra một file JFLAP."""

        self._stop_worker()

        try:

            machine = load_jff(path)

        except JffLoadError as error:

            self.tm = None
            self.simulation = None
            self.machine_path = None
            self.machine_key = ""
            self._sync_visualizer_tabs("")
            self.diagram_tab.set_machine(None)

            self.machine_name_label.configure(text="Nạp máy thất bại", foreground=COLORS["red"])

            self.machine_info_var.set(str(error))

            self._update_controls()

            if show_error:
                messagebox.showerror(
                    "Lỗi nạp JFLAP",
                    str(error)
                )

            return

        except (OSError, TypeError, ValueError) as error:

            self.tm = None
            self.simulation = None
            self.machine_key = ""
            self._sync_visualizer_tabs("")
            self.diagram_tab.set_machine(None)

            if show_error:
                messagebox.showerror(
                    "Lỗi",
                    str(error)
                )

            self._update_controls()
            return

        
        
        

        self.tm = machine

        self.machine_path = path

        self.machine_key = self._classify_machine(path, machine)

        self.simulation = None

        self.session_input = ""

        self.history_records.clear()

        self.has_started = False

        self.comparison_var.set("")

        self._clear_history_display()

        self.machine_name_label.configure(text=f"Đã nạp {path.name}", foreground=COLORS["green"])

        
        if self.machine_key in MACHINE_LABELS:
            self.machine_var.set(MACHINE_LABELS[self.machine_key])

        self._update_machine_info()
        self.diagram_tab.set_machine(machine)
        self._sync_visualizer_tabs(self.machine_key)
        self._update_visualizers()

        self._reset_visual_state()

        self._validate_inputs()

        self.status_bar_var.set(
            f"Đã nạp máy Turing: {path.name}"
        )

        self._update_controls()

    def _update_machine_info(self) -> None:
        """Cập nhật panel Machine Info."""

        if self.tm is None:
            self.machine_info_var.set(
                "Chưa nạp máy Turing."
            )
            self.info_states_var.set("—")
            self.info_transitions_var.set("—")
            self.info_sigma_var.set("—")
            self.info_gamma_var.set("—")
            self.info_start_var.set("—")
            self.info_accept_var.set("—")
            self.info_blank_var.set("—")
            return

        info = self.tm.get_info()
        self.info_states_var.set(str(info["states_count"]))
        self.info_transitions_var.set(str(info["transitions_count"]))
        self.info_sigma_var.set(", ".join(info["sigma"]))
        self.info_gamma_var.set(", ".join(info["gamma"]))
        self.info_start_var.set(str(info["start_state"]))
        self.info_accept_var.set(", ".join(info["accept_states"]))
        self.info_blank_var.set(str(info["blank"]))

    
    
    

    def _validate_step_limit(
        self
    ) -> tuple[bool, int | None]:
        """Kiểm tra step_limit."""

        value = self.limit_var.get().strip()

        if not value:
            return False, None

        if not value.isdigit():
            return False, None

        limit = int(value)

        if limit < 1:
            return False, None

        return True, limit

    def _validate_inputs(self) -> bool:
        

        machine_available = self.tm is not None

        limit_valid, _ = self._validate_step_limit()

        self.limit_entry.configure(
            style=(
                "Valid.TEntry"
                if limit_valid
                else "Invalid.TEntry"
            )
        )

        if not machine_available:
            self.validation_var.set("Chưa nạp máy Turing.")

        elif not limit_valid:
            self.validation_var.set(
                "Step limit phải là số nguyên >= 1."
            )

        else:
            self.validation_var.set("")

        self._update_controls()

        return (
            machine_available
            and limit_valid
            and self.tm is not None
        )

    def _on_input_changed(
        self,
        *args: Any
    ) -> None:
        """Xử lý khi input thay đổi."""

        if self.worker is not None and self.worker.is_alive():
            return

        self._invalidate_simulation()

        self._validate_inputs()
        self._update_visualizers()

    def _on_limit_changed(
        self,
        *args: Any
    ) -> None:
        """Xử lý khi step_limit thay đổi."""

        if self.worker is not None and self.worker.is_alive():
            return

        self._invalidate_simulation()

        self._validate_inputs()

    def _invalidate_simulation(self) -> None:
        """Xóa phiên mô phỏng khi input hoặc giới hạn thay đổi."""

        self.simulation = None

        self.history_records.clear()

        self.has_started = False

        self.comparison_var.set("")

        self._clear_history_display()

        self._reset_visual_state()

    
    
    

    def _prepare_simulation(self) -> bool:
        """Tạo hoặc tái sử dụng phiên mô phỏng."""

        if self.tm is None or not self._validate_inputs():
            return False

        assert self.tm is not None

        valid_limit, step_limit = self._validate_step_limit()

        if not valid_limit or step_limit is None:
            return False

        input_str = self.input_var.get()

        
        if (
            self.simulation is None
            or self.session_input != input_str
            or self.session_limit != step_limit
        ):

            self.simulation = Simulation(
                tm=self.tm,
                input_str=input_str,
                step_limit=step_limit
            )

            self.session_input = input_str

            self.session_limit = step_limit

            self.history_records.clear()

            self.has_started = False

            self._clear_history_display()

            self.comparison_var.set("")

        return True

    def _reset_visual_state(self) -> None:
        """Đưa các thành phần hiển thị về trạng thái ban đầu."""

        self.state_var.set("Chưa chạy")

        self.steps_var.set("0")

        self.head_var.set("0")

        if hasattr(self, "diagram_tab"):
            self.diagram_tab.reset()

        self.transition_var.set("Chưa có")

        self.outcome_var.set("Chưa chạy")

        self.outcome_label.configure(
            foreground="#64748B"
        )

        self.last_snapshot = None

        self.last_tape_data = None

        self.tape_canvas.delete("all")

        if self.tm is not None:

            self.state_var.set(
                self.tm.start_state
            )

            self._render_tape(
                {
                    "state": self.tm.start_state,
                    "head": 0,
                    "tape_view": "",
                    "tape_view_start": 0,
                    "tape_view_end": 0,
                    "steps": 0,
                    "status": Status.RUNNING
                },
                (0, -1, "")
            )

            if self.tm.start_state in self.tm.accept_states:
                self.state_label.configure(
                    foreground="#16803C"
                )

            else:
                self.state_label.configure(
                    foreground="#0F172A"
                )

    
    
    

    def _on_step(self) -> None:
        """Thực hiện chính xác một bước mô phỏng."""

        if self.worker is not None and self.worker.is_alive():
            return

        if not self._prepare_simulation():
            return

        assert self.simulation is not None

        previous_steps = self.simulation.steps

        status = self.simulation.step()

        self.has_started = True

        
        if self.simulation.steps > previous_steps:

            record = self.simulation.history[-1]

            self._append_history(record)

            self.transition_var.set(
                self._format_transition(record)
            )

            self.diagram_tab.apply_step(record, status)

        self._refresh_simulation_ui()

        self._update_status_text(status)

        self._update_controls()

    
    
    

    def _on_run(self) -> None:
        """Chạy liên tục bằng worker thread."""

        if not self._prepare_simulation():
            return

        
        if (
            self.worker is not None
            and self.worker.is_alive()
        ):

            if self.run_active:
                return

            self.worker_resume.set()

            self.run_active = True

            self.status_bar_var.set(
                "Đang tiếp tục mô phỏng..."
            )

            self._start_blink()

            self._update_controls()

            return

        assert self.simulation is not None

        self.worker_stop = threading.Event()

        self.worker_resume = threading.Event()

        self.worker_resume.set()

        simulation = self.simulation

        stop_event = self.worker_stop

        resume_event = self.worker_resume

        self.run_active = True

        self.has_started = True

        self.worker = threading.Thread(
            target=self._worker_run,
            args=(
                simulation,
                stop_event,
                resume_event
            ),
            daemon=True,
            name="TuringSimulationWorker"
        )

        self.worker.start()

        self.status_bar_var.set(
            "Đang chạy mô phỏng..."
        )

        self._start_blink()

        self._update_controls()

    def _worker_run(
        self,
        simulation: Simulation,
        stop_event: threading.Event,
        resume_event: threading.Event
    ) -> None:
        """Worker thực hiện từng bước mô phỏng."""

        while not stop_event.is_set():

            
            if not resume_event.wait(timeout=0.05):
                continue

            if stop_event.is_set():
                break

            previous_steps = simulation.steps

            status = simulation.step()

            
            if simulation.steps > previous_steps:

                record = simulation.history[-1]

                snapshot = simulation.snapshot()

                tape_data = self._extract_tape_data(
                    simulation
                )

                self.event_queue.put(
                    (
                        "step",
                        record,
                        snapshot,
                        tape_data,
                        status
                    )
                )

            else:

                snapshot = simulation.snapshot()

                tape_data = self._extract_tape_data(
                    simulation
                )

            
            if status != Status.RUNNING:

                self.event_queue.put(
                    (
                        "done",
                        status,
                        snapshot,
                        tape_data
                    )
                )

                return

            
            delay_seconds = max(
                MIN_INTERVAL_MS / 1000,
                self.run_interval_ms / 1000
            )

            deadline = time.monotonic() + delay_seconds

            while time.monotonic() < deadline:

                if stop_event.is_set():
                    return

                if not resume_event.is_set():
                    break

                remaining = deadline - time.monotonic()

                stop_event.wait(
                    min(0.02, max(0.001, remaining))
                )

        return

    
    
    

    def _on_pause(self) -> None:
        """Tạm dừng worker bằng threading.Event."""

        if self.worker is None or not self.worker.is_alive():
            return

        self.worker_resume.clear()

        self.run_active = False

        self.status_bar_var.set(
            "Đã tạm dừng mô phỏng."
        )

        self._stop_blink()

        self._update_controls()

    
    
    

    def _on_reset(self) -> None:
        """Dừng worker và reset phiên mô phỏng."""

        self._stop_worker()

        if self.simulation is not None:
            self.simulation.reset()

        self.history_records.clear()

        self.has_started = False

        self._clear_history_display()

        self.transition_var.set(
            "Chưa có"
        )

        self.comparison_var.set("")

        self._reset_visual_state()

        self.status_bar_var.set(
            "Đã reset máy Turing."
        )

        self._update_controls()

    def _stop_worker(self) -> None:
        """Yêu cầu worker kết thúc và chờ dừng."""

        if self.worker is not None and self.worker.is_alive():

            self.worker_stop.set()

            
            self.worker_resume.set()

            self.worker.join(timeout=1.0)

        self.run_active = False

        self._stop_blink()

        self.worker = None

    
    
    

    @staticmethod
    def _extract_tape_data(
        simulation: Simulation
    ) -> tuple[int, int, str]:
        """Lấy toàn bộ đoạn băng khác blank."""

        min_index, max_index = simulation.tape.range()

        if simulation.tape.is_empty():
            return 0, -1, ""

        return (
            min_index,
            max_index,
            simulation.tape.to_string(
                min_index,
                max_index
            )
        )

    def _refresh_simulation_ui(self) -> None:
        """Cập nhật giao diện từ phiên mô phỏng."""

        if self.simulation is None:
            return

        snapshot = self.simulation.snapshot()

        tape_data = self._extract_tape_data(
            self.simulation
        )

        self._update_display(
            snapshot,
            tape_data
        )

        self._render_outcome(
            self.simulation.status
        )

    def _update_display(
        self,
        snapshot: dict[str, object],
        tape_data: tuple[int, int, str] | None
    ) -> None:
        """Cập nhật trạng thái, head, steps và băng."""

        self.last_snapshot = snapshot

        self.last_tape_data = tape_data

        state = str(snapshot["state"])

        head = int(snapshot["head"])

        steps = int(snapshot["steps"])

        self.state_var.set(state)

        self.head_var.set(str(head))

        self.steps_var.set(str(steps))

        if self.tm is not None:

            color = (
                "#16803C"
                if state in self.tm.accept_states
                else "#0F172A"
            )

            self.state_label.configure(
                foreground=color
            )

        self._render_tape(
            snapshot,
            tape_data
        )

        if hasattr(self, "diagram_tab"):
            self.diagram_tab.set_outcome(
                str(snapshot.get("status", Status.RUNNING)),
                state,
            )

        if self.has_started:

            self._render_outcome(
                str(snapshot["status"])
            )

    
    
    

    def _render_tape(
        self,
        snapshot: dict[str, object],
        tape_data: tuple[int, int, str] | None
    ) -> None:
        """Vẽ các ô băng trên Canvas."""

        canvas = self.tape_canvas

        canvas.delete("all")

        head = int(snapshot["head"])

        
        
        

        if (
            self.show_full_tape_var.get()
            and tape_data is not None
        ):

            tape_min, tape_max, tape_string = tape_data

            if tape_max < tape_min:

                start_index = head - TAPE_VIEW_MARGIN

                end_index = head + TAPE_VIEW_MARGIN

                symbols = (
                    "□" * (
                        end_index - start_index + 1
                    )
                )

            else:

                start_index = min(
                    tape_min,
                    head
                ) - TAPE_VIEW_MARGIN

                end_index = max(
                    tape_max,
                    head
                ) + TAPE_VIEW_MARGIN

                if (
                    end_index - start_index + 1
                    > MAX_FULL_TAPE_CELLS
                ):

                    radius = MAX_FULL_TAPE_CELLS // 2

                    start_index = head - radius

                    end_index = head + radius

                    canvas.create_text(
                        8,
                        8,
                        anchor="nw",
                        text=(
                            "Băng quá dài, đang hiển thị "
                            "vùng gần đầu đọc."
                        ),
                        fill="#B45309",
                        font=("Segoe UI", 9)
                    )

                symbols = ""

                for index in range(start_index, end_index + 1):

                    offset = index - tape_min

                    if (
                        0 <= offset < len(tape_string)
                        and tape_min <= index <= tape_max
                    ):

                        symbols += tape_string[offset]

                    else:

                        symbols += "□"

        else:

            symbols = str(snapshot.get("tape_view", ""))

            start_index = int(
                snapshot.get("tape_view_start", head)
            )

            if not symbols:

                symbols = "□"

                start_index = head

        
        
        

        canvas.update_idletasks()
        viewport_width = max(160, canvas.winfo_width())
        canvas_height = max(100, canvas.winfo_height())
        cell_height = min(CELL_HEIGHT, max(34, canvas_height - 58))
        max_visible_cells = max(1, int((viewport_width - 40) // 20))

        if len(symbols) > max_visible_cells:
            head_offset = head - start_index
            first_offset = max(0, min(
                head_offset - max_visible_cells // 2,
                len(symbols) - max_visible_cells,
            ))
            symbols = symbols[first_offset:first_offset + max_visible_cells]
            start_index += first_offset

        total_cells = len(symbols)
        cell_width = min(CELL_WIDTH, (viewport_width - 40) / max(1, total_cells))
        total_width = viewport_width

        canvas.configure(
            scrollregion=(0, 0, total_width, canvas_height)
        )

        
        
        

        head_offset = head - start_index

        tape_start_x = max(12, (viewport_width - total_cells * cell_width) / 2)
        head_x = (
            tape_start_x
            + head_offset * cell_width
            + cell_width / 2
        )

        
        group_height = 25 + cell_height + 16
        cell_top = max(25, (canvas_height - group_height) / 2 + 25)

        self._head_text_id = canvas.create_text(
            head_x,
            cell_top - 22,
            text="HEAD",
            fill=COLORS["red"],
            font=("Segoe UI", 8, "bold")
        )

        self._head_arrow_id = canvas.create_polygon(
            head_x - 7,
            cell_top - 14,
            head_x + 7,
            cell_top - 14,
            head_x,
            cell_top - 5,
            fill=COLORS["red"],
            outline="#7F1D1D"
        )

        
        
        

        for offset, symbol in enumerate(symbols):

            index = start_index + offset

            x1 = tape_start_x + offset * cell_width

            x2 = x1 + cell_width

            y1 = cell_top

            y2 = y1 + cell_height

            if symbol == "□":

                fill = "#EEF2F7"

                text_color = COLORS["muted"]

            elif symbol in MARKER_SYMBOLS:

                fill = COLORS["blue_light"]

                text_color = COLORS["blue_hover"]

            else:

                fill = "#FFFFFF"

                text_color = COLORS["ink"]

            
            if index == head:
                fill = "#FFF4D6"

            rect_id = canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill=fill,
                outline=COLORS["blue"] if index == head else COLORS["border"],
                width=2 if index == head else 1
            )

            canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=symbol,
                fill=text_color,
                font=("Consolas", 14, "bold")
            )

            canvas.create_text(
                (x1 + x2) / 2,
                y2 + 13,
                text=str(index),
                fill=COLORS["secondary"],
                font=("Consolas", 8)
            )

            if index == head:
                self._head_cell_box = (x1, y1, x2, y2)
                self._head_glow_id = canvas.create_rectangle(
                    x1 + 2, y1 + 2, x2 - 2, y2 - 2,
                    fill="", outline="#F1B94E", width=1,
                )
                self._head_rings = [
                    canvas.create_rectangle(
                        x1 + inset, y1 + inset, x2 - inset, y2 - inset,
                        fill="", outline=color, width=1,
                    )
                    for inset, color in ((1, "#E7A93B"), (4, "#F4C96B"), (7, "#F9DEA1"))
                ]
                self._head_scan_id = canvas.create_line(
                    x1 + cell_width * 0.35, y1 + 6,
                    x1 + cell_width * 0.35, y2 - 6,
                    fill="#E8A83E", width=2, stipple="gray50",
                )
                self._head_trail_ids = [
                    canvas.create_line(0, 0, 0, 0, fill=color, width=width, stipple="gray50")
                    for color, width in (("#F2C66D", 3), ("#D99A2B", 1))
                ]
                self._head_spark_ids = [
                    canvas.create_oval(0, 0, 0, 0, fill=color, outline="")
                    for color in ("#F0B84B", "#F7D98E", "#D99A2B")
                ]

    
    
    

    def _schedule_blink(self) -> None:
        """Khởi tạo vòng lặp nhấp nháy đầu đọc."""

        if self.closing:
            return

        self._blink_tick()

    def _blink_tick(self) -> None:
        
        if self.closing:
            return
        if (self.run_active or self.has_started) and hasattr(self, "_head_cell_box"):
            x1, y1, x2, y2 = self._head_cell_box
            phase = (time.perf_counter() * 0.62) % 1.0
            wave = 0.5 - 0.5 * math.cos(phase * 2 * math.pi)
            width = x2 - x1
            center_x = (x1 + x2) / 2
            beam_x = x1 + 5 + wave * max(1, width - 10)
            bob = math.sin(phase * 2 * math.pi) * 1.5
            canvas = self.tape_canvas

            
            canvas.coords(self._head_scan_id, beam_x, y1 + 5, beam_x, y2 - 5)
            for trail_id, distance in zip(self._head_trail_ids, (5, 10)):
                trail_x = max(x1 + 3, beam_x - distance)
                canvas.coords(trail_id, trail_x, y1 + 9, trail_x, y2 - 9)

            
            for i, ring_id in enumerate(self._head_rings):
                inset = 1 + i * 3 + 1.5 * (0.5 + 0.5 * math.sin(phase * 2 * math.pi + i * 1.8))
                canvas.coords(ring_id, x1 + inset, y1 + inset, x2 - inset, y2 - inset)
                canvas.itemconfigure(ring_id, outline=("#E5A52E", "#F0BD55", "#F7D98E")[i])

            
            orbit = 12 + width * 0.12
            for i, spark_id in enumerate(self._head_spark_ids):
                angle = phase * 2 * math.pi + i * (2 * math.pi / 3)
                sx = center_x + math.cos(angle) * orbit
                sy = y1 - 12 + math.sin(angle) * 3
                radius = 1.5 if i == 0 else 1
                canvas.coords(spark_id, sx - radius, sy - radius, sx + radius, sy + radius)

            canvas.coords(self._head_arrow_id,
                center_x - 7, y1 - 14 + bob,
                center_x + 7, y1 - 14 + bob,
                center_x, y1 - 5 + bob)
            canvas.coords(self._head_text_id, center_x, y1 - 22 + bob)
            canvas.itemconfigure(self._head_text_id,
                fill="#B45309" if wave > 0.82 else COLORS["red"])
            canvas.itemconfigure(self._head_scan_id, width=2 if wave > 0.5 else 1)
            canvas.itemconfigure(self._head_glow_id,
                outline="#E5A52E" if wave < 0.5 else "#F0BD55",
                width=1 if wave < 0.5 else 2)
        self.blink_after_id = self.after(BLINK_INTERVAL_MS, self._blink_tick)
    def _start_blink(self) -> None:
        """Bật animation đầu đọc."""

        self.blink_on = True

    def _stop_blink(self) -> None:
        """Dừng trạng thái animation đang chạy."""

        self.blink_on = True

        if self.last_snapshot is not None:

            self._render_tape(
                self.last_snapshot,
                self.last_tape_data
            )

    
    
    

    def _format_transition(
        self,
        record: StepRecord
    ) -> str:
        """Định dạng chuyển tiếp vừa thực hiện."""

        return (
            f"({record.state_before}, "
            f"{record.read_symbol}) "
            f"-> "
            f"({record.state_after}, "
            f"{record.write_symbol}, "
            f"{record.direction})"
        )

    def _render_outcome(
        self,
        status: str
    ) -> None:
        """Hiển thị kết luận và màu tương ứng."""

        if not self.has_started:

            text = "Chưa chạy"

            color = "#64748B"

        elif status == Status.ACCEPT:

            text = "ACCEPT"

            color = STATUS_COLORS[Status.ACCEPT]

        elif status == Status.REJECT:

            text = "REJECT"

            color = STATUS_COLORS[Status.REJECT]

        elif status == Status.UNKNOWN:

            text = "CHƯA KẾT LUẬN (UNKNOWN)"

            color = STATUS_COLORS[Status.UNKNOWN]

        else:

            text = "ĐANG CHẠY (RUNNING)"

            color = STATUS_COLORS[Status.RUNNING]

        self.outcome_var.set(text)

        self.outcome_label.configure(
            foreground=color
        )

    def _update_status_text(
        self,
        status: str
    ) -> None:
        """Cập nhật status bar sau mỗi bước."""

        status_text = {
            Status.ACCEPT: "Máy đã ACCEPT.",
            Status.REJECT: "Máy đã REJECT.",
            Status.UNKNOWN: "Đã đạt step_limit. Chưa kết luận.",
            Status.RUNNING: "Máy vẫn đang chạy."
        }

        self.status_bar_var.set(
            status_text.get(
                status,
                str(status)
            )
        )

    
    
    

    def _append_history(
        self,
        record: StepRecord
    ) -> None:
        """Thêm một bước vào lịch sử và Treeview."""

        self.history_records.append(record)

        self.history_tree.insert(
            "",
            "end",
            values=(
                record.step_no,
                record.state_before,
                record.read_symbol,
                record.write_symbol,
                record.direction,
                record.head_pos
            )
        )

        self.history_count_var.set(f"{len(self.history_records):,} bước")

        children = self.history_tree.get_children()

        if children:

            self.history_tree.see(
                children[-1]
            )

    def _clear_history_display(self) -> None:
        """Đồng bộ và xóa lịch sử dữ liệu cùng lịch sử hiển thị."""

        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        self.history_records.clear()
        if hasattr(self, "history_count_var"):
            self.history_count_var.set("0 bước")

    
    
    

    def _on_export_log(self) -> None:
        """Xuất lịch sử mô phỏng thành CSV."""

        if not self.history_records:

            messagebox.showwarning(
                "Không có dữ liệu",
                "Chưa có lịch sử mô phỏng để xuất."
            )

            return

        output_path = filedialog.asksaveasfilename(
            title="Xuất lịch sử mô phỏng",
            defaultextension=".csv",
            initialfile="turing_history.csv",
            filetypes=[
                ("CSV files", "*.csv"),
                ("All files", "*.*")
            ]
        )

        if not output_path:
            return

        try:

            export_history_csv(
                self.history_records,
                output_path
            )

        except OSError as error:

            messagebox.showerror(
                "Lỗi xuất CSV",
                str(error)
            )

            return

        self.status_bar_var.set(
            f"Đã xuất CSV: {output_path}"
        )

        messagebox.showinfo(
            "Xuất thành công",
            f"Đã lưu lịch sử tại:\n{output_path}"
        )

    
    
    

    def _on_compare(self) -> None:
        """So sánh máy Turing M1/M2 với reference."""

        if self.machine_key not in {"m1", "m2"}:

            messagebox.showinfo(
                "Reference",
                "Chức năng reference chỉ hỗ trợ M1 và M2."
            )

            return

        if self.worker is not None and self.worker.is_alive():

            messagebox.showwarning(
                "Máy đang chạy",
                "Hãy Pause hoặc Reset trước khi so sánh."
            )

            return

        if self.tm is None:
            return

        if (
            self.comparison_thread is not None
            and self.comparison_thread.is_alive()
        ):
            return

        assert self.tm is not None

        valid_limit, limit = self._validate_step_limit()

        if not valid_limit or limit is None:
            return

        tm = self.tm

        input_str = self.input_var.get()

        machine_key = self.machine_key

        self.compare_button.configure(
            state="disabled"
        )

        self.comparison_var.set(
            "Đang chạy đối chiếu..."
        )

        self.status_bar_var.set(
            "Đang so sánh với reference..."
        )

        self.comparison_thread = threading.Thread(
            target=self._worker_compare,
            args=(
                tm,
                input_str,
                limit,
                machine_key
            ),
            daemon=True,
            name="ReferenceComparisonWorker"
        )

        self.comparison_thread.start()

    def _worker_compare(
        self,
        tm: TuringMachine,
        input_str: str,
        step_limit: int,
        machine_key: str
    ) -> None:
        """Worker chạy simulator và reference độc lập."""

        try:

            if machine_key == "m1":

                reference_result = reference_m1(
                    input_str
                )

            else:

                reference_result = reference_m2(
                    input_str
                )

            simulation = Simulation(
                tm=tm,
                input_str=input_str,
                step_limit=step_limit
            )

            simulation.run()

            tm_result = simulation.get_result()

            comparison = compare_with_reference(
                tm_result,
                reference_result
            )

            self.event_queue.put(
                (
                    "comparison_done",
                    comparison
                )
            )

        except (ValueError, TypeError, RuntimeError) as error:

            self.event_queue.put(
                (
                    "comparison_error",
                    str(error)
                )
            )

    def _handle_comparison_result(
        self,
        comparison: dict[str, object]
    ) -> None:
        """Hiển thị kết quả đối chiếu."""

        expected = comparison["expected"]

        actual = comparison["actual"]

        match = bool(comparison["match"])

        expected_data = expected

        actual_data = actual

        assert isinstance(expected_data, dict)

        assert isinstance(actual_data, dict)

        text = (
            f"Reference: {expected_data['status']}"
            f" | Output: {expected_data['output']}\n"
            f"TM: {actual_data['status']}"
            f" | Output: {actual_data['output']}\n"
        )

        if match:

            text += "KẾT QUẢ: MATCH"

            self.comparison_label.configure(
                foreground="#16803C"
            )

        else:

            text += "KẾT QUẢ: MISMATCH"

            self.comparison_label.configure(
                foreground="#DC2626"
            )

        self.comparison_var.set(text)

        self.compare_button.configure(
            state="normal"
        )

        self.status_bar_var.set(
            "Đã hoàn thành đối chiếu reference."
        )

    
    
    

    def _on_run_tests(self) -> None:
        """Chạy tất cả unittest trong thư mục tests."""

        if not TESTS_DIR.exists():

            messagebox.showerror(
                "Không tìm thấy tests",
                f"Không tìm thấy thư mục:\n{TESTS_DIR}"
            )

            return

        if (
            self.test_thread is not None
            and self.test_thread.is_alive()
        ):
            return

        self.test_button.configure(
            state="disabled"
        )

        self.status_bar_var.set(
            "Đang chạy test suite..."
        )

        self.test_thread = threading.Thread(
            target=self._worker_tests,
            daemon=True,
            name="UnitTestWorker"
        )

        self.test_thread.start()

    def _worker_tests(self) -> None:
        """Worker thực hiện unittest discovery."""

        try:

            loader = unittest.TestLoader()

            suite = loader.discover(
                start_dir=str(TESTS_DIR),
                pattern="test*.py",
                top_level_dir=str(BASE_DIR)
            )

            result = unittest.TestResult()

            suite.run(result)

            failures = [
                test.id()
                for test, traceback_text in result.failures
            ]

            errors = [
                test.id()
                for test, traceback_text in result.errors
            ]

            details = []

            for test, traceback_text in (
                result.failures + result.errors
            ):

                details.append(
                    f"{test.id()}\n{traceback_text}"
                )

            summary = {
                "tests_run": result.testsRun,
                "failures": len(result.failures),
                "errors": len(result.errors),
                "skipped": len(result.skipped),
                "failure_names": failures,
                "error_names": errors,
                "details": details
            }

            self.event_queue.put(
                (
                    "tests_done",
                    summary
                )
            )

        except (ImportError, OSError, ValueError, RuntimeError) as error:

            self.event_queue.put(
                (
                    "tests_error",
                    str(error)
                )
            )

    def _handle_test_result(
        self,
        summary: dict[str, Any]
    ) -> None:
        """Hiển thị kết quả chạy test suite."""

        tests_run = summary["tests_run"]

        failures = summary["failures"]

        errors = summary["errors"]

        skipped = summary["skipped"]

        passed = tests_run - failures - errors - skipped

        text = (
            f"Số test: {tests_run}\n"
            f"PASS: {passed}\n"
            f"FAIL: {failures}\n"
            f"ERROR: {errors}\n"
            f"SKIP: {skipped}"
        )

        details = summary["details"]

        if details:

            text += "\n\nChi tiết lỗi:\n"

            text += "\n".join(
                details[:5]
            )

        self.test_button.configure(
            state="normal"
        )

        self.status_bar_var.set(
            f"Test suite hoàn thành: "
            f"{passed}/{tests_run} PASS."
        )

        messagebox.showinfo(
            "Kết quả test suite",
            text
        )

    
    
    

    def _on_tape_mode_changed(self) -> None:
        """Chuyển đổi giữa băng thu gọn và băng đầy đủ."""

        if self.last_snapshot is not None:

            self._render_tape(
                self.last_snapshot,
                self.last_tape_data
            )

    
    
    

    def _on_speed_changed(
        self,
        value: str
    ) -> None:
        """Cập nhật khoảng thời gian giữa hai bước."""

        self.run_interval_ms = max(
            MIN_INTERVAL_MS,
            min(
                MAX_INTERVAL_MS,
                int(float(value))
            )
        )

        self.speed_label_var.set(
            f"{self.run_interval_ms} ms"
        )

    
    
    

    def _update_controls(self) -> None:
        """Cập nhật trạng thái các nút điều khiển."""

        limit_valid, _ = self._validate_step_limit()

        machine_available = self.tm is not None

        worker_alive = (
            self.worker is not None
            and self.worker.is_alive()
        )

        session_locked = worker_alive

        comparison_busy = (
            self.comparison_thread is not None
            and self.comparison_thread.is_alive()
        )

        tests_busy = (
            self.test_thread is not None
            and self.test_thread.is_alive()
        )

        can_execute = (
            machine_available
            and limit_valid
            and not self.run_active
            and not session_locked
        )

        self.step_button.configure(
            state="normal" if can_execute else "disabled"
        )

        
        can_resume = (
            machine_available
            and limit_valid
            and not self.run_active
        )

        self.run_button.configure(
            state="normal" if can_resume else "disabled"
        )

        self.pause_button.configure(
            state="normal" if self.run_active else "disabled"
        )

        self.reset_button.configure(
            state="normal" if machine_available else "disabled"
        )

        self.input_entry.configure(
            state="disabled" if session_locked else "normal"
        )

        self.limit_entry.configure(
            state="disabled" if session_locked else "normal"
        )

        self.export_button.configure(
            state=(
                "normal"
                if self.history_records
                else "disabled"
            )
        )

        self.compare_button.configure(
            state=(
                "normal"
                if (
                    machine_available
                    and self.machine_key in {"m1", "m2"}
                    and not session_locked
                    and not comparison_busy
                )
                else "disabled"
            )
        )

        self.test_button.configure(
            state="disabled" if tests_busy else "normal"
        )

    
    
    

    def _schedule_queue_poll(self) -> None:
        """Lập lịch nhận sự kiện từ worker."""

        if self.closing:
            return

        self._poll_queue()

        self.poll_after_id = self.after(
            QUEUE_POLL_INTERVAL_MS,
            self._schedule_queue_poll
        )

    def _poll_queue(self) -> None:
        """Nhận và xử lý dữ liệu worker."""

        while True:

            try:

                event = self.event_queue.get_nowait()

            except queue.Empty:

                break

            event_type = event[0]

            
            
            

            if event_type == "step":

                _, record, snapshot, tape_data, status = event

                self._append_history(record)

                self.has_started = True

                self.transition_var.set(
                    self._format_transition(record)
                )

                self.diagram_tab.apply_step(record, status)

                self._update_display(
                    snapshot,
                    tape_data
                )

                self._update_status_text(status)

            
            
            

            elif event_type == "done":

                _, status, snapshot, tape_data = event

                self.run_active = False

                self.has_started = True

                self._update_display(
                    snapshot,
                    tape_data
                )

                self._render_outcome(status)

                self._update_status_text(status)

                self._stop_blink()

                self.status_bar_var.set(
                    f"Mô phỏng kết thúc: {status}"
                )

            
            
            

            elif event_type == "comparison_done":

                self._handle_comparison_result(
                    event[1]
                )

            elif event_type == "comparison_error":

                self.compare_button.configure(
                    state="normal"
                )

                self.comparison_var.set(
                    f"Lỗi đối chiếu: {event[1]}"
                )

                self.status_bar_var.set(
                    "Đối chiếu reference thất bại."
                )

            
            
            

            elif event_type == "tests_done":

                self._handle_test_result(
                    event[1]
                )

            elif event_type == "tests_error":

                self.test_button.configure(
                    state="normal"
                )

                messagebox.showerror(
                    "Lỗi chạy test suite",
                    str(event[1])
                )

                self.status_bar_var.set(
                    "Test suite thất bại."
                )

        self._update_controls()

    
    
    

    def _on_close(self) -> None:
        """Dừng worker và đóng ứng dụng."""

        self.closing = True

        self.batch_tab.cancel_event.set()

        self._stop_worker()

        if self.blink_after_id is not None:

            try:
                self.after_cancel(
                    self.blink_after_id
                )

            except tk.TclError:
                pass

        if self.poll_after_id is not None:

            try:
                self.after_cancel(
                    self.poll_after_id
                )

            except tk.TclError:
                pass

        self.destroy()






def main() -> None:
    """Khởi chạy giao diện mô phỏng."""

    app = TuringSimulatorApp()

    app.mainloop()


if __name__ == "__main__":
    main()
