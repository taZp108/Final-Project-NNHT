

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .visualizers import (
    BookingView,
    TransactionView,
    analyze_bookings,
    analyze_transactions,
    format_binary,
    format_hour,
)


class TransactionVisualizer(ttk.Frame):
    

    def __init__(self, master: tk.Misc, colors: dict[str, str]) -> None:
        super().__init__(master, padding=16)
        self.colors = colors
        self.view: TransactionView = analyze_transactions("")
        self.selected = 0
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=2, minsize=190)
        self.rowconfigure(3, weight=3, minsize=160)

        summary = ttk.Frame(self, style="Surface.TFrame", padding=(12, 10))
        summary.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for column in range(3):
            summary.columnconfigure(column, weight=1)
        self.summary_vars = [tk.StringVar(value="—") for _ in range(3)]
        self.binary_vars = [tk.StringVar(value="") for _ in range(3)]
        for column, title in enumerate(("Số dư đầu", "Giao dịch", "Số dư cuối")):
            block = ttk.Frame(summary, style="Surface.TFrame")
            block.grid(row=0, column=column, sticky="ew", padx=(0, 14))
            ttk.Label(block, text=title, style="Muted.TLabel").pack(anchor="w")
            ttk.Label(block, textvariable=self.summary_vars[column], style="Section.TLabel").pack(anchor="w", pady=(2, 0))
            ttk.Label(block, textvariable=self.binary_vars[column], style="Muted.TLabel", font=("Consolas", 9)).pack(anchor="w")

        chart_box = ttk.Frame(self, style="Surface.TFrame", padding=(8, 6))
        chart_box.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        chart_box.columnconfigure(0, weight=1)
        chart_box.rowconfigure(0, weight=1)
        self.chart = tk.Canvas(chart_box, background=colors["surface"], highlightthickness=1, highlightbackground=colors["border"], height=220)
        self.chart.grid(row=0, column=0, sticky="nsew")
        self.chart.bind("<Configure>", lambda _event: self.draw_chart())
        self.chart.bind("<Button-1>", self._on_chart_click)
        self.chart_value = tk.StringVar(value="")
        ttk.Label(chart_box, textvariable=self.chart_value, style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(5, 0))

        ttk.Label(self, text="Giao dịch", style="Section.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 5))
        table = ttk.Frame(self, style="Surface.TFrame")
        table.grid(row=3, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        columns = ("number", "operation", "amount", "balance", "result")
        self.ledger = ttk.Treeview(table, columns=columns, show="headings", selectmode="browse")
        for col, label, width in zip(columns, ("STT", "Thao tác", "Số tiền", "Số dư", "Kết quả"), (70, 180, 150, 150, 170)):
            self.ledger.heading(col, text=label)
            self.ledger.column(col, width=width, minwidth=60, anchor="w" if col == "operation" else "center", stretch=True)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.ledger.yview)
        self.ledger.configure(yscrollcommand=scroll.set)
        self.ledger.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.ledger.bind("<<TreeviewSelect>>", self._on_row_selected)
        self.ledger.tag_configure("credit", foreground=colors["green"])
        self.ledger.tag_configure("skipped", foreground=colors["red"])
        self.after_idle(self.draw_chart)

    def update_input(self, value: str) -> None:
        
        self.view = analyze_transactions(value)
        for item in self.ledger.get_children():
            self.ledger.delete(item)
        if self.view.error:
            for variable in self.summary_vars + self.binary_vars:
                variable.set("—")
            self.chart_value.set(self.view.error)
            self.draw_chart()
            return
        view = self.view
        self.summary_vars[0].set(f"{view.opening_balance:,}")
        self.summary_vars[1].set(str(view.transaction_count))
        self.summary_vars[2].set(f"{view.final_balance:,}")
        self.binary_vars[0].set(format_binary(view.opening_balance))
        self.binary_vars[1].set("")
        self.binary_vars[2].set(format_binary(view.final_balance))
        for row in view.rows:
            amount = "—" if row.amount is None else f"{row.amount:,}  ·  {format_binary(row.amount)}"
            balance = f"{row.balance:,}  ·  {format_binary(row.balance)}"
            tag = "skipped" if row.result == "Bỏ qua" else ("credit" if row.operation == "Cộng" else "")
            self.ledger.insert("", "end", iid=str(row.number), values=(row.number, row.operation, amount, balance, row.result), tags=(tag,))
        self.selected = min(self.selected, len(view.balances) - 1)
        self.draw_chart()

    def draw_chart(self) -> None:
        
        canvas, view = self.chart, self.view
        canvas.delete("all")
        if view.error or not view.balances:
            canvas.create_text(20, 20, anchor="nw", text=view.error or "Nhập input M1 để xem số dư.", fill=self.colors["secondary"], font=("Segoe UI", 10))
            return
        width, height = max(canvas.winfo_width(), 320), max(canvas.winfo_height(), 150)
        left, right, top, bottom = 64, width - 22, 20, height - 34
        low, high = min(view.balances), max(view.balances)
        padding = max(1.0, (high - low) * 0.12, abs(low) * 0.04, abs(high) * 0.04)
        low, high = max(0.0, low - padding), high + padding
        if high <= low:
            high = low + 1
        def x_at(index: int) -> float:
            return left if len(view.balances) == 1 else left + index * (right - left) / (len(view.balances) - 1)
        def y_at(balance: int) -> float:
            return bottom - (balance - low) * (bottom - top) / (high - low)
        for tick in range(5):
            value = low + (high - low) * tick / 4
            y = y_at(value)
            canvas.create_line(left, y, right, y, fill=self.colors["border"], dash=(2, 4))
            canvas.create_text(left - 8, y, text=f"{value:,.0f}", anchor="e", fill=self.colors["secondary"], font=("Segoe UI", 8))
        for index in range(len(view.balances) - 1):
            rising = view.balances[index + 1] >= view.balances[index]
            color = self.colors["green"] if rising else self.colors["red"]
            canvas.create_line(x_at(index), y_at(view.balances[index]), x_at(index + 1), y_at(view.balances[index + 1]), fill=color, width=2, smooth=True)
        if len(view.balances) == 1:
            canvas.create_line(left, y_at(view.balances[0]), right, y_at(view.balances[0]), fill=self.colors["blue"], width=2)
        for index, balance in enumerate(view.balances):
            x, y = x_at(index), y_at(balance)
            radius = 6 if index == self.selected else 3.5
            color = self.colors["blue"] if index == self.selected else self.colors["ink"]
            canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill=color, outline=self.colors["surface"], width=1)
        canvas.create_text(left, height - 12, text="Ban đầu", anchor="w", fill=self.colors["secondary"], font=("Segoe UI", 8))
        canvas.create_text(right, height - 12, text="Giao dịch", anchor="e", fill=self.colors["secondary"], font=("Segoe UI", 8))
        row = view.rows[self.selected]
        self.chart_value.set(f"{row.operation}  ·  số dư {row.balance:,} ({format_binary(row.balance)})")

    def _select(self, selected: int) -> None:
        
        self.selected = max(0, min(len(self.view.balances) - 1, selected))
        item = str(self.selected)
        if self.ledger.exists(item):
            self.ledger.selection_set(item)
            self.ledger.focus(item)
            self.ledger.see(item)
        self.draw_chart()

    def _on_row_selected(self, _event: tk.Event) -> None:
        selected = self.ledger.selection()
        if selected:
            self.selected = int(selected[0])
            self.draw_chart()

    def _on_chart_click(self, event: tk.Event) -> None:
        if not self.view.balances:
            return
        width = max(self.chart.winfo_width(), 320)
        left, right = 64, width - 22
        index = 0 if len(self.view.balances) == 1 else round((event.x-left) * (len(self.view.balances)-1) / max(1, right-left))
        self._select(index)


class BookingVisualizer(ttk.Frame):
    

    def __init__(self, master: tk.Misc, colors: dict[str, str]) -> None:
        super().__init__(master, padding=16)
        self.colors = colors
        self.view: BookingView = analyze_bookings("")
        self.selected = 0
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=2, minsize=200)
        self.rowconfigure(3, weight=2, minsize=150)
        summary = ttk.Frame(self, style="Surface.TFrame", padding=(12, 10))
        summary.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for column in range(3):
            summary.columnconfigure(column, weight=1)
        self.summary_vars = [tk.StringVar(value="—") for _ in range(3)]
        for column, title in enumerate(("Khung giờ", "Trùng lịch", "Kết quả")):
            block = ttk.Frame(summary, style="Surface.TFrame")
            block.grid(row=0, column=column, sticky="ew", padx=(0, 14))
            ttk.Label(block, text=title, style="Muted.TLabel").pack(anchor="w")
            ttk.Label(block, textvariable=self.summary_vars[column], style="Section.TLabel").pack(anchor="w", pady=(2, 0))

        timeline_box = ttk.Frame(self, style="Surface.TFrame", padding=(8, 6))
        timeline_box.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        timeline_box.columnconfigure(0, weight=1)
        timeline_box.rowconfigure(0, weight=1)
        self.timeline = tk.Canvas(timeline_box, background=colors["surface"], highlightthickness=1, highlightbackground=colors["border"], height=230)
        timeline_scroll = ttk.Scrollbar(timeline_box, orient="vertical", command=self.timeline.yview)
        self.timeline.configure(yscrollcommand=timeline_scroll.set)
        self.timeline.grid(row=0, column=0, sticky="nsew")
        timeline_scroll.grid(row=0, column=1, sticky="ns")
        self.timeline.bind("<Configure>", lambda _event: self.draw_timeline())

        ttk.Label(self, text="Lịch phòng", style="Section.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 5))
        list_box = ttk.Frame(self, style="Surface.TFrame")
        list_box.grid(row=3, column=0, sticky="nsew")
        list_box.columnconfigure(0, weight=1)
        list_box.rowconfigure(0, weight=1)
        columns = ("number", "start", "end", "duration", "status")
        self.booking_list = ttk.Treeview(list_box, columns=columns, show="headings", selectmode="browse")
        for col, label, width in zip(columns, ("STT", "Bắt đầu", "Kết thúc", "Thời lượng", "Trạng thái"), (70, 130, 130, 140, 180)):
            self.booking_list.heading(col, text=label)
            self.booking_list.column(col, width=width, minwidth=60, anchor="center", stretch=True)
        booking_scroll = ttk.Scrollbar(list_box, orient="vertical", command=self.booking_list.yview)
        self.booking_list.configure(yscrollcommand=booking_scroll.set)
        self.booking_list.grid(row=0, column=0, sticky="nsew")
        booking_scroll.grid(row=0, column=1, sticky="ns")
        self.booking_list.bind("<<TreeviewSelect>>", self._on_selected)
        self.overlap_text = tk.Text(self, height=3, wrap="word", font=("Segoe UI", 9), relief="flat", background=colors["app"], foreground=colors["secondary"], padx=8, pady=5, state="disabled")
        self.overlap_text.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self.after_idle(self.draw_timeline)

    def update_input(self, value: str) -> None:
        
        self.view = analyze_bookings(value)
        for item in self.booking_list.get_children():
            self.booking_list.delete(item)
        if self.view.error:
            self.summary_vars[0].set("—")
            self.summary_vars[1].set("—")
            self.summary_vars[2].set("Input lỗi")
            self._set_overlap_text(self.view.error)
            self.draw_timeline()
            return
        self.summary_vars[0].set(str(len(self.view.bookings)))
        self.summary_vars[1].set(str(len(self.view.overlaps)))
        self.summary_vars[2].set("Trùng lịch" if self.view.overlaps else "Không trùng")
        for booking in self.view.bookings:
            status = "Bị trùng" if booking.overlaps else "Không trùng"
            self.booking_list.insert("", "end", iid=str(booking.number), values=(booking.number, format_hour(booking.start), format_hour(booking.end), f"{booking.end-booking.start} giờ", status))
        details = "\n".join(f"Khung {pair.first} ↔ Khung {pair.second}   ·   {format_hour(pair.start)} – {format_hour(pair.end)}" for pair in self.view.overlaps) or "Không có lịch trùng"
        self._set_overlap_text(details)
        if self.view.bookings:
            self.selected = min(max(self.selected, 1), len(self.view.bookings))
        self.draw_timeline()

    def _set_overlap_text(self, value: str) -> None:
        self.overlap_text.configure(state="normal")
        self.overlap_text.delete("1.0", "end")
        self.overlap_text.insert("1.0", value)
        self.overlap_text.configure(state="disabled")

    def draw_timeline(self) -> None:
        
        canvas, view = self.timeline, self.view
        canvas.delete("all")
        width = max(canvas.winfo_width(), 360)
        left, right = 92, width - 22
        plot_width = max(1, right-left)
        x_at = lambda hour: left + hour * plot_width / 24
        content_height = max(58, 42 + len(view.bookings) * 38)
        for hour in range(0, 25, 4):
            x = x_at(hour)
            canvas.create_line(x, 28, x, content_height, fill=self.colors["border"], dash=(2, 3))
            canvas.create_text(x, 13, text=format_hour(hour), fill=self.colors["secondary"], font=("Segoe UI", 8))
        for booking in view.bookings:
            y = 42 + (booking.number-1)*38
            canvas.create_text(10, y+11, text=f"Khung {booking.number}", anchor="w", fill=self.colors["ink"], font=("Segoe UI", 9, "bold"))
            x1, x2 = x_at(booking.start), x_at(booking.end)
            fill = self.colors["red"] if booking.overlaps else self.colors["blue"]
            canvas.create_rectangle(x1, y, x2, y+22, fill=fill, outline="")
            for pair in view.overlaps:
                if booking.number in (pair.first, pair.second):
                    canvas.create_rectangle(x_at(pair.start), y+3, x_at(pair.end), y+19, fill="#FCA5A5", outline="")
            canvas.create_text(x1+5, y+11, text=format_hour(booking.start), anchor="w", fill=self.colors["ink"], font=("Segoe UI", 8, "bold"))
            canvas.create_text(x2-5, y+11, text=format_hour(booking.end), anchor="e", fill=self.colors["ink"], font=("Segoe UI", 8, "bold"))
            if booking.number == self.selected:
                canvas.create_rectangle(x1-2, y-2, x2+2, y+24, outline=self.colors["ink"], width=2)
        canvas.configure(scrollregion=(0, 0, width, content_height))

    def _on_selected(self, _event: tk.Event) -> None:
        selected = self.booking_list.selection()
        if selected:
            self.selected = int(selected[0])
            self.draw_timeline()

