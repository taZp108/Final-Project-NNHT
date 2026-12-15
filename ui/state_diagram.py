

from __future__ import annotations

import math
import tkinter as tk
from collections import defaultdict
from typing import Callable
from tkinter import ttk
from tkinter import font as tkfont

from turing.machine import Status, StepRecord, TuringMachine


class TransitionTable(ttk.Frame):
    

    ROW_HEIGHT = 36
    MAX_REQUESTED_ROWS = 6
    HEADER_BG = "#F8FAFC"

    def __init__(self, master: tk.Misc, on_select: Callable[[tuple[str, str, str, str, str]], None],
                 colors: dict[str, str]) -> None:
        super().__init__(master, style="Surface.TFrame")
        self.on_select = on_select
        self.colors = colors
        self.records: list[tuple[str, str, str, str, str]] = []
        self.rows: list[tk.Frame] = []
        self.row_widgets: dict[tk.Widget, int] = {}
        self.selected_index: int | None = None
        self.hover_index: int | None = None
        self._scrollbar_visible = False
        self._hover_job: str | None = None
        self._sync_job: str | None = None
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = tk.Frame(self, background=self.HEADER_BG, highlightthickness=1,
                          highlightbackground=colors["border"])
        self.header = header
        header.grid(row=0, column=0, sticky="ew")
        self._configure_columns(header)
        header.grid_columnconfigure(4, weight=0, minsize=0)
        for column, title in enumerate(("Từ trạng thái", "Đọc/Ghi", "Hướng", "Đến trạng thái")):
            label = tk.Label(header, text=title, anchor="w", background=self.HEADER_BG,
                             foreground=colors.get("secondary", colors["muted"]),
                             font=("Segoe UI", 9, "bold"),
                             padx=7, pady=6)
            label.grid(row=0, column=column, sticky="ew")
            self.row_widgets[label] = -1

        body = ttk.Frame(self, style="Surface.TFrame")
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(body, background="#FFFFFF", highlightthickness=1,
                                highlightbackground=colors["border"], borderwidth=0)
        self.scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._scroll_changed)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.scrollbar.grid_remove()
        self.inner = tk.Frame(self.canvas, background="#FFFFFF")
        self.inner_window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._schedule_scroll_sync)
        self.canvas.bind("<Configure>", self._canvas_resized)
        self.canvas.bind("<MouseWheel>", self._mouse_wheel)
        self._placeholder()

    @staticmethod
    def _configure_columns(parent: tk.Misc) -> None:
        for column, weight in enumerate((3, 2, 1, 3)):
            parent.grid_columnconfigure(column, weight=weight, uniform="transition-columns")

    def set_records(self, records: list[tuple[str, str, str, str, str]]) -> None:
        self.records = list(records)
        self.selected_index = None
        self.hover_index = None
        for row in self.rows:
            row.destroy()
        self.rows.clear()
        self.row_widgets.clear()
        if not self.records:
            self._placeholder()
        else:
            for index, (source, read, write, direction, target) in enumerate(self.records):
                row = tk.Frame(self.inner, background="#FFFFFF")
                row.grid(row=index, column=0, sticky="ew")
                self._configure_columns(row)
                values = (source, f"{read}/{write}", direction, target)
                for column, value in enumerate(values):
                    family = "Consolas" if column in (1, 2) else "Segoe UI"
                    label = tk.Label(row, text=value, anchor="w" if column in (0, 3) else "center",
                                     background="#FFFFFF", foreground=self.colors["ink"],
                                     font=(family, 10), padx=7, pady=6, takefocus=0)
                    label.grid(row=0, column=column, sticky="ew")
                    self.row_widgets[label] = index
                    label.bind("<Button-1>", lambda _event, item=index: self._select(item))
                    label.bind("<Enter>", lambda _event, item=index: self._hover(item))
                    label.bind("<Leave>", self._defer_hover_clear)
                separator = tk.Frame(row, height=1, background=self.colors["border"])
                separator.grid(row=1, column=0, columnspan=4, sticky="ew")
                self.row_widgets[row] = index
                row.bind("<Button-1>", lambda _event, item=index: self._select(item))
                row.bind("<Enter>", lambda _event, item=index: self._hover(item))
                row.bind("<Leave>", self._defer_hover_clear)
                self.rows.append(row)
        requested = min(max(1, len(self.records)), self.MAX_REQUESTED_ROWS) * self.ROW_HEIGHT
        self.canvas.configure(height=requested)
        self.canvas.yview_moveto(0)
        self._schedule_scroll_sync()
        self._paint_rows()

    def _placeholder(self) -> None:
        row = tk.Frame(self.inner, background="#FFFFFF")
        row.grid(row=0, column=0, sticky="ew")
        label = tk.Label(row, text="Không có transition", anchor="w", background="#FFFFFF",
                         foreground=self.colors["muted"], font=("Segoe UI", 9), padx=8, pady=7)
        label.grid(row=0, column=0, sticky="ew")
        self.inner.grid_columnconfigure(0, weight=1)
        self.rows.append(row)

    def _scroll_changed(self, first: str, last: str) -> None:
        self.scrollbar.set(first, last)
        visible = float(first) > 0 or float(last) < 1
        if visible == self._scrollbar_visible:
            return
        self._scrollbar_visible = visible
        if visible:
            self.scrollbar.grid()
            self.header.grid_columnconfigure(4, minsize=16)
        else:
            self.scrollbar.grid_remove()
            self.header.grid_columnconfigure(4, minsize=0)

    def _schedule_scroll_sync(self, _event=None) -> None:
        if self._sync_job is None:
            self._sync_job = self.after_idle(self._sync_scrollregion)

    def _sync_scrollregion(self) -> None:
        self._sync_job = None
        self.canvas.configure(scrollregion=(0, 0, self.canvas.winfo_width(), self.inner.winfo_reqheight()))
        self._scroll_changed(*self.canvas.yview())

    def _canvas_resized(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self.inner_window, width=event.width)
        self._schedule_scroll_sync()

    def _mouse_wheel(self, event: tk.Event) -> str:
        if self.scrollbar.winfo_ismapped():
            self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def _select(self, index: int) -> None:
        if 0 <= index < len(self.records):
            self.selected_index = index
            self._paint_rows()
            self.on_select(self.records[index])

    def select(self, index: int, notify: bool = False) -> None:
        if 0 <= index < len(self.records):
            self.selected_index = index
            self._paint_rows()
            row = self.rows[index]
            top, bottom = row.winfo_y(), row.winfo_y() + row.winfo_height()
            view_top = self.canvas.canvasy(0)
            view_bottom = view_top + self.canvas.winfo_height()
            if top < view_top or bottom > view_bottom:
                self.canvas.yview_moveto(max(0.0, top / max(1, self.inner.winfo_height())))
            if notify:
                self.on_select(self.records[index])

    def clear_selection(self) -> None:
        if self.selected_index is not None:
            self.selected_index = None
            self._paint_rows()

    def _hover(self, index: int) -> None:
        if self._hover_job is not None:
            self.after_cancel(self._hover_job)
            self._hover_job = None
        self.hover_index = index
        self._paint_rows()

    def _defer_hover_clear(self, _event=None) -> None:
        if self._hover_job is not None:
            self.after_cancel(self._hover_job)
        self._hover_job = self.after(45, self._clear_hover)

    def _clear_hover(self) -> None:
        self._hover_job = None
        pointer_x, pointer_y = self.winfo_pointerxy()
        widget = self.winfo_containing(pointer_x, pointer_y)
        while widget is not None and widget is not self:
            if widget in self.row_widgets:
                self.hover_index = self.row_widgets[widget]
                self._paint_rows()
                return
            widget = getattr(widget, "master", None)
        self.hover_index = None
        self._paint_rows()

    def _paint_rows(self) -> None:
        for index, row in enumerate(self.rows):
            if index == self.selected_index:
                background = "#DBEAFE"
            elif index == self.hover_index:
                background = "#F1F5F9"
            else:
                background = "#FFFFFF" if index % 2 == 0 else "#FAFBFC"
            row.configure(background=background)
            for child in row.winfo_children():
                if isinstance(child, tk.Label):
                    child.configure(background=background)


class StateDiagram(ttk.Frame):
    

    NODE_RADIUS = 25
    NODE_SPACING = 112
    COMPONENT_GAP_X = 230
    COMPONENT_GAP_Y = 120
    FORCE_ITERATIONS = 120
    COLORS = {
        "ink": "#172033", "muted": "#64748B", "border": "#CBD5E1",
        "blue": "#2563EB", "blue_fill": "#DBEAFE", "green": "#15803D",
        "green_fill": "#DCFCE7", "red": "#B91C1C", "red_fill": "#FEE2E2",
        "amber": "#B45309", "amber_fill": "#FEF3C7", "canvas": "#FFFFFF",
    }

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master, padding=10)
        self.machine: TuringMachine | None = None
        self.positions: dict[str, tuple[float, float]] = {}
        self.node_items: dict[str, dict[str, int]] = {}
        self.edge_items: dict[tuple[str, str, int], dict[str, int]] = {}
        self.edge_transitions: dict[tuple[str, str, int], tuple[str, str, str, str, str]] = {}
        self.transition_groups: dict[tuple[str, str, str, str, str], tuple[str, str, int]] = {}
        self.outgoing: dict[str, list[tuple[str, str, str, str, str]]] = {}
        self.incoming: dict[str, list[tuple[str, str, str, str, str]]] = {}
        self.current_state: str | None = None
        self.selected_state: str | None = None
        self.current_edge: tuple[str, str, int] | None = None
        self.edge_override: tuple[str, str, int] | None = None
        self.hovered_edge: tuple[str, str, int] | None = None
        self.label_mode = "Tự động"
        self.outcome = Status.RUNNING
        self.zoom = 1.0
        self._drag_origin: tuple[int, int] | None = None
        self._dragged = False
        self._node_radius = self.NODE_RADIUS
        self._inspected_state: str | None = None
        self._needs_fit = False
        self._inspector_resize_job: str | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self)
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        ttk.Label(toolbar, text="Tìm kiếm", style="Muted.TLabel").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=18)
        self.search_entry.pack(side="left", padx=(0, 5))
        self.search_entry.bind("<Return>", self._search)
        ttk.Button(toolbar, text="Tìm", command=self._search).pack(side="left", padx=(0, 12))

        self.panes = ttk.Panedwindow(self, orient="horizontal")
        self.panes.grid(row=1, column=0, sticky="nsew")
        graph = ttk.Frame(self, style="Surface.TFrame", padding=4)
        graph.columnconfigure(0, weight=1)
        graph.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(graph, background=self.COLORS["canvas"], highlightthickness=1, highlightbackground=self.COLORS["border"], cursor="fleur")
        self.x_scroll = ttk.Scrollbar(graph, orient="horizontal", command=self.canvas.xview)
        self.y_scroll = ttk.Scrollbar(graph, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=self.x_scroll.set, yscrollcommand=self.y_scroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.y_scroll.grid(row=0, column=1, sticky="ns")
        self.x_scroll.grid(row=1, column=0, sticky="ew")
        self.canvas.bind("<ButtonPress-1>", self._pan_start)
        self.canvas.bind("<B1-Motion>", self._pan_move)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_click)
        self.canvas.bind("<MouseWheel>", self._mouse_wheel)
        self.canvas.bind("<Motion>", self._canvas_motion)
        self.canvas.bind("<Map>", self._on_canvas_map)

        self.inspector = ttk.Frame(self, style="Surface.TFrame", padding=12, width=360)
        self.inspector.columnconfigure(0, weight=1)
        self.inspector.rowconfigure(5, weight=1)
        self.inspector.rowconfigure(7, weight=1)
        self.panes.add(graph, weight=4)
        self.panes.add(self.inspector, weight=1)
        self.after_idle(self._set_initial_sash)
        ttk.Label(self.inspector, text="Trạng thái", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.state_name_var = tk.StringVar(value="—")
        ttk.Label(self.inspector, textvariable=self.state_name_var,
                  font=("Segoe UI", 13, "bold")).grid(row=1, column=0, sticky="w", pady=(3, 1))
        self.state_meta_var = tk.StringVar(value="")
        self.state_meta_label = ttk.Label(self.inspector, textvariable=self.state_meta_var, style="Muted.TLabel", wraplength=320)
        self.state_meta_label.grid(row=2, column=0, sticky="w", pady=(0, 7))
        ttk.Separator(self.inspector, orient="horizontal").grid(row=3, column=0, sticky="ew", pady=(0, 5))
        self._section_heading(self.inspector, "Transition đi ra", 4)
        self.out_table = TransitionTable(self.inspector, self._out_selected, self.COLORS)
        self.out_table.grid(row=5, column=0, sticky="nsew", pady=(4, 8))
        self._section_heading(self.inspector, "Transition đi vào", 6)
        self.in_table = TransitionTable(self.inspector, self._in_selected, self.COLORS)
        self.in_table.grid(row=7, column=0, sticky="nsew", pady=(4, 0))
        self.inspector.rowconfigure(5, weight=0)
        self.inspector.rowconfigure(7, weight=0)
        self.inspector.bind("<Configure>", self._inspector_resized)

    def _inspector_resized(self, event: tk.Event) -> None:
        if self._inspector_resize_job is not None:
            return
        self._inspector_resize_job = self.after_idle(self._apply_inspector_resize)

    def _apply_inspector_resize(self) -> None:
        self._inspector_resize_job = None
        self._resize_inspector(self.inspector.winfo_width(), self.inspector.winfo_height())

    def _resize_inspector(self, event_width: int, event_height: int) -> None:
        width = max(160, event_width - 28)
        if int(self.state_meta_label.cget("wraplength") or 0) != width:
            self.state_meta_label.configure(wraplength=width)
        if self.machine is None or self.selected_state is None:
            out_count = in_count = 0
        else:
            out_count = len(self.outgoing.get(self.selected_state, ()))
            in_count = len(self.incoming.get(self.selected_state, ()))
        available_rows = max(1, min(TransitionTable.MAX_REQUESTED_ROWS,
                                    (event_height - 205) // (2 * TransitionTable.ROW_HEIGHT)))
        out_height = min(max(1, out_count), available_rows) * TransitionTable.ROW_HEIGHT
        in_height = min(max(1, in_count), available_rows) * TransitionTable.ROW_HEIGHT
        if int(self.out_table.canvas.cget("height")) != out_height:
            self.out_table.canvas.configure(height=out_height)
        if int(self.in_table.canvas.cget("height")) != in_height:
            self.in_table.canvas.configure(height=in_height)
        out_weight = int(out_count > available_rows)
        in_weight = int(in_count > available_rows)
        if int(self.inspector.grid_rowconfigure(5)["weight"]) != out_weight:
            self.inspector.rowconfigure(5, weight=out_weight)
        if int(self.inspector.grid_rowconfigure(7)["weight"]) != in_weight:
            self.inspector.rowconfigure(7, weight=in_weight)

    def _set_initial_sash(self) -> None:
        try:
            width = self.panes.winfo_width()
            if width > 500:
                self.panes.sashpos(0, max(420, int(width * 0.70)))
        except tk.TclError:
            pass

    def _section_heading(self, parent: tk.Misc, title: str, row: int) -> None:
        block = ttk.Frame(parent)
        block.grid(row=row, column=0, sticky="ew", pady=(2, 0))
        block.columnconfigure(0, weight=1)
        ttk.Label(block, text=title, style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Separator(block, orient="horizontal").grid(row=1, column=0, sticky="ew", pady=(4, 0))

    def set_machine(self, machine: TuringMachine | None) -> None:
        
        self.machine = machine
        self.canvas.delete("all")
        self.positions.clear()
        self.node_items.clear()
        self.edge_items.clear()
        self.edge_transitions.clear()
        self.transition_groups.clear()
        self.outgoing.clear()
        self.incoming.clear()
        self.current_edge = None
        self.edge_override = None
        self.hovered_edge = None
        self.outcome = Status.RUNNING
        self._inspected_state = None
        self.zoom = 1.0
        self._needs_fit = machine is not None
        if machine is None:
            self.current_state = None
            self.selected_state = None
            self._show_inspector(None)
            self.canvas.configure(scrollregion=(0, 0, 1, 1))
            return

        states = sorted(machine.states)
        self.outgoing = {state: [] for state in states}
        self.incoming = {state: [] for state in states}
        grouped: dict[tuple[str, str], list[tuple[str, str, str, str, str]]] = defaultdict(list)
        adjacency: dict[str, set[str]] = {state: set() for state in states}
        for (source, read_symbol), (target, write_symbol, direction) in machine.transitions.items():
            transition = (source, read_symbol, write_symbol, direction, target)
            self.outgoing[source].append(transition)
            self.incoming[target].append(transition)
            grouped[(source, target)].append(transition)
            adjacency[source].add(target)
        for values in (*self.outgoing.values(), *self.incoming.values()):
            values.sort(key=lambda item: (item[0], item[1], item[2], item[3], item[4]))

        self._node_radius = max(self.NODE_RADIUS, min(38, 14 + max(map(len, states), default=1) * 2))
        layout, unreachable = self._layout_positions(machine, states, adjacency)
        margin = self._node_radius + 70
        self.positions = {state: (x + margin, y + margin) for state, (x, y) in layout.items()}
        if unreachable:
            unreachable_x = min(self.positions[state][0] for state in unreachable)
            unreachable_y = min(self.positions[state][1] for state in unreachable)
            self.canvas.create_text(unreachable_x, unreachable_y - self._node_radius - 24,
                                    text="Không tới được", fill=self.COLORS["muted"],
                                    font=("Segoe UI", 10), tags=("unreachable-title",))

        self.current_state = machine.start_state
        self.selected_state = machine.start_state
        self._draw_edges(grouped)
        self._draw_nodes(machine)
        self._refresh_node(machine.start_state)
        for pair in self.edge_items:
            self._refresh_edge(pair)
        self._show_inspector(machine.start_state)
        self._needs_fit = False
        self._set_scrollregion()
        self.after_idle(lambda: self._focus_state(machine.start_state) if machine.start_state in self.positions else None)

    def _layout_positions(self, machine: TuringMachine, states: list[str], adjacency: dict[str, set[str]]) -> tuple[dict[str, tuple[float, float]], set[str]]:
        
        index = 0
        indices: dict[str, int] = {}
        lowlink: dict[str, int] = {}
        stack: list[str] = []
        on_stack: set[str] = set()
        components: list[tuple[str, ...]] = []

        def connect(state: str) -> None:
            nonlocal index
            indices[state] = lowlink[state] = index
            index += 1
            stack.append(state)
            on_stack.add(state)
            for target in sorted(adjacency[state]):
                if target not in indices:
                    connect(target)
                    lowlink[state] = min(lowlink[state], lowlink[target])
                elif target in on_stack:
                    lowlink[state] = min(lowlink[state], indices[target])
            if lowlink[state] == indices[state]:
                members: list[str] = []
                while stack:
                    member = stack.pop()
                    on_stack.remove(member)
                    members.append(member)
                    if member == state:
                        break
                components.append(tuple(sorted(members)))

        for state in sorted(states):
            if state not in indices:
                connect(state)

        component_of = {state: component_id for component_id, members in enumerate(components) for state in members}
        dag: dict[int, set[int]] = {component_id: set() for component_id in range(len(components))}
        indegree = {component_id: 0 for component_id in dag}
        for source, targets in adjacency.items():
            source_component = component_of[source]
            for target in targets:
                target_component = component_of[target]
                if source_component != target_component and target_component not in dag[source_component]:
                    dag[source_component].add(target_component)
                    indegree[target_component] += 1

        ready = sorted((item for item, degree in indegree.items() if degree == 0), key=lambda item: components[item])
        topological: list[int] = []
        while ready:
            component_id = ready.pop(0)
            topological.append(component_id)
            for target_component in sorted(dag[component_id], key=lambda item: components[item]):
                indegree[target_component] -= 1
                if indegree[target_component] == 0:
                    ready.append(target_component)
                    ready.sort(key=lambda item: components[item])

        start_component = component_of[machine.start_state]
        levels: dict[int, int] = {start_component: 0}
        for component_id in topological:
            if component_id not in levels:
                continue
            for target_component in dag[component_id]:
                levels[target_component] = max(levels.get(target_component, 0), levels[component_id] + 1)

        rank_layers: dict[int, list[int]] = defaultdict(list)
        unreachable_components = []
        for component_id, members in enumerate(components):
            if component_id in levels:
                rank_layers[levels[component_id]].append(component_id)
            else:
                unreachable_components.append(component_id)
        for rank, component_ids in rank_layers.items():
            component_ids.sort(key=lambda item: components[item])

        
        for _ in range(6):
            for rank in sorted(rank_layers):
                if rank == min(rank_layers):
                    continue
                lower_rank = {item: pos for pos, item in enumerate(rank_layers[rank])}
                def predecessor_center(item: int) -> tuple[float, tuple[str, ...]]:
                    peers = [source for source in range(len(components)) if item in dag[source] and source in levels]
                    weights = [rank_layers[levels[source]].index(source) / max(1, len(rank_layers[levels[source]]) - 1) for source in peers]
                    return (sum(weights) / len(weights) if weights else 0.5, components[item])
                rank_layers[rank].sort(key=predecessor_center)
            for rank in sorted(rank_layers, reverse=True):
                if rank == max(rank_layers):
                    continue
                def successor_center(item: int) -> tuple[float, tuple[str, ...]]:
                    peers = [target for target in dag[item] if target in levels]
                    weights = [rank_layers[levels[target]].index(target) / max(1, len(rank_layers[levels[target]]) - 1) for target in peers]
                    return (sum(weights) / len(weights) if weights else 0.5, components[item])
                rank_layers[rank].sort(key=successor_center)

        local_layouts: dict[int, dict[str, tuple[float, float]]] = {}
        extents: dict[int, tuple[float, float]] = {}
        for component_id, members in enumerate(components):
            local = self._force_layout_component(members, adjacency)
            if machine.start_state in members:
                sx, sy = local[machine.start_state]
                angle = math.pi - math.atan2(sy, sx)
                cosine, sine = math.cos(angle), math.sin(angle)
                local = {state: (x*cosine-y*sine, x*sine+y*cosine) for state, (x, y) in local.items()}
            xs = [point[0] for point in local.values()]
            ys = [point[1] for point in local.values()]
            local_layouts[component_id] = local
            extents[component_id] = (max(xs)-min(xs)+2*self._node_radius+42,
                                     max(ys)-min(ys)+2*self._node_radius+42)

        rank_width = {rank: max(extents[item][0] for item in items) for rank, items in rank_layers.items()}
        rank_height = {rank: sum(extents[item][1] for item in items) + self.COMPONENT_GAP_Y*max(0, len(items)-1)
                       for rank, items in rank_layers.items()}
        max_height = max(rank_height.values(), default=0.0)
        rank_x: dict[int, float] = {}
        cursor_x = 0.0
        for rank in sorted(rank_layers):
            cursor_x += rank_width[rank] / 2
            rank_x[rank] = cursor_x
            cursor_x += rank_width[rank] / 2 + self.COMPONENT_GAP_X

        positions: dict[str, tuple[float, float]] = {}
        for rank, component_ids in rank_layers.items():
            cursor_y = (max_height-rank_height[rank])/2
            for component_id in component_ids:
                width, height = extents[component_id]
                center_y = cursor_y + height/2
                local = local_layouts[component_id]
                xs = [point[0] for point in local.values()]
                ys = [point[1] for point in local.values()]
                center_local_x = (min(xs)+max(xs))/2
                center_local_y = (min(ys)+max(ys))/2
                for state, (x, y) in local.items():
                    positions[state] = (rank_x[rank]+x-center_local_x, center_y+y-center_local_y)
                cursor_y += height + self.COMPONENT_GAP_Y

        unreachable = {state for item in unreachable_components for state in components[item]}
        if unreachable_components:
            unreachable_components.sort(key=lambda item: components[item])
            unreachable_width = max(extents[item][0] for item in unreachable_components)
            unreachable_height = sum(extents[item][1] for item in unreachable_components) + self.COMPONENT_GAP_Y*max(0, len(unreachable_components)-1)
            cursor_y = (max_height-unreachable_height)/2
            unreachable_x = cursor_x + unreachable_width/2
            for component_id in unreachable_components:
                width, height = extents[component_id]
                local = local_layouts[component_id]
                xs = [point[0] for point in local.values()]
                ys = [point[1] for point in local.values()]
                center_local_x = (min(xs)+max(xs))/2
                center_local_y = (min(ys)+max(ys))/2
                center_y = cursor_y + height/2
                for state, (x, y) in local.items():
                    positions[state] = (unreachable_x+x-center_local_x, center_y+y-center_local_y)
                cursor_y += height + self.COMPONENT_GAP_Y

        min_x = min((x for x, _ in positions.values()), default=0.0)
        min_y = min((y for _, y in positions.values()), default=0.0)
        positions = {state: (x-min_x, y-min_y) for state, (x, y) in positions.items()}
        return positions, unreachable

    def _force_layout_component(self, members: tuple[str, ...], adjacency: dict[str, set[str]]) -> dict[str, tuple[float, float]]:
        
        ordered = sorted(members)
        count = len(ordered)
        if count == 1:
            return {ordered[0]: (0.0, 0.0)}
        columns = math.ceil(math.sqrt(count))
        rows = math.ceil(count/columns)
        spacing = float(self.NODE_SPACING)
        positions = {state: ((index % columns-(columns-1)/2)*spacing,
                             (index // columns-(rows-1)/2)*spacing)
                     for index, state in enumerate(ordered)}
        links = sorted((source, target) for source in ordered for target in adjacency[source]
                       if target in positions and source != target)
        k = spacing
        for iteration in range(self.FORCE_ITERATIONS):
            displacement = {state: [0.0, 0.0] for state in ordered}
            for left_index, left in enumerate(ordered):
                lx, ly = positions[left]
                for right in ordered[left_index+1:]:
                    rx, ry = positions[right]
                    dx, dy = lx-rx, ly-ry
                    distance = max(0.01, math.hypot(dx, dy))
                    force = k*k/distance
                    fx, fy = dx/distance*force, dy/distance*force
                    displacement[left][0] += fx
                    displacement[left][1] += fy
                    displacement[right][0] -= fx
                    displacement[right][1] -= fy
            for source, target in links:
                sx, sy = positions[source]
                tx, ty = positions[target]
                dx, dy = sx-tx, sy-ty
                distance = max(0.01, math.hypot(dx, dy))
                force = distance*distance/k
                fx, fy = dx/distance*force, dy/distance*force
                displacement[source][0] -= fx
                displacement[source][1] -= fy
                displacement[target][0] += fx
                displacement[target][1] += fy
            temperature = spacing*0.18*(1-iteration/self.FORCE_ITERATIONS)+1.5
            for state in ordered:
                dx, dy = displacement[state]
                distance = max(0.01, math.hypot(dx, dy))
                move = min(distance, temperature)
                positions[state] = (positions[state][0]+dx/distance*move,
                                    positions[state][1]+dy/distance*move)
        center_x = (min(x for x, _ in positions.values())+max(x for x, _ in positions.values()))/2
        center_y = (min(y for _, y in positions.values())+max(y for _, y in positions.values()))/2
        return {state: (x-center_x, y-center_y) for state, (x, y) in positions.items()}

    def _draw_edges(self, grouped: dict[tuple[str, str], list[tuple[str, str, str, str, str]]]) -> None:
        
        for (source, target), transitions in sorted(grouped.items()):
            transitions.sort(key=lambda item: (item[1], item[2], item[3]))
            lane_count = len(transitions)
            for lane_index, transition in enumerate(transitions):
                _, read, write, direction, _ = transition
                label = f"{read}/{write}, {direction}"
                edge_key = (source, target, lane_index)
                edge_tag = f"edge:{source}:{target}:{lane_index}"
                color = self.COLORS["border"]
                if source == target:
                    x, y = self.positions[source]
                    radius = self._node_radius + lane_index * 18
                    coords = (x-radius*.72, y-radius*1.35, x+radius*.72, y-radius*2.7)
                    line_id = self.canvas.create_arc(*coords, start=20, extent=320, style="arc", outline=color,
                        width=1.4, tags=("edge", edge_tag))
                    arrow_id = self.canvas.create_line(x+radius*.7, y-radius*1.6, x+radius*.52, y-radius*1.2,
                        fill=color, width=1.4, arrow=tk.LAST, tags=("edge", edge_tag))
                    label_id = self.canvas.create_text(x, y-radius*2.55, text=label, fill=self.COLORS["muted"],
                        font=("Consolas", 9), tags=("edge-label", edge_tag))
                else:
                    x1, y1 = self.positions[source]
                    x2, y2 = self.positions[target]
                    dx, dy = x2-x1, y2-y1
                    length = max(1.0, math.hypot(dx, dy))
                    ux, uy = dx/length, dy/length
                    start = (x1+ux*self._node_radius, y1+uy*self._node_radius)
                    end = (x2-ux*self._node_radius, y2-uy*self._node_radius)
                    px, py = -uy, ux
                    reverse = (target, source) in grouped
                    lane_offset = (lane_index-(lane_count-1)/2)*22
                    curve = (28 if reverse else 0) + lane_offset
                    control = ((start[0]+end[0])/2+px*curve, (start[1]+end[1])/2+py*curve)
                    points = []
                    for step in range(13):
                        t = step/12
                        omt = 1-t
                        points.extend((omt*omt*start[0]+2*omt*t*control[0]+t*t*end[0],
                                       omt*omt*start[1]+2*omt*t*control[1]+t*t*end[1]))
                    line_id = self.canvas.create_line(*points, fill=color, width=1.4, smooth=True, arrow=tk.LAST,
                        tags=("edge", edge_tag))
                    label_x = .25*start[0]+.5*control[0]+.25*end[0]
                    label_y = .25*start[1]+.5*control[1]+.25*end[1]
                    label_id = self.canvas.create_text(label_x, label_y-8, text=label, fill=self.COLORS["muted"],
                        font=("Consolas", 9), justify="center", tags=("edge-label", edge_tag))
                bbox = self.canvas.bbox(label_id)
                bg_id = 0
                if bbox:
                    pad = 3
                    bg_id = self.canvas.create_rectangle(bbox[0]-pad, bbox[1]-pad, bbox[2]+pad, bbox[3]+pad,
                        fill="#FFFFFF", outline="#E2E8F0", width=1, tags=("edge-label-bg", edge_tag))
                    self.canvas.tag_lower(bg_id, label_id)
                    self.canvas.tag_raise(label_id, bg_id)
                ids = {"line": line_id, "label": label_id, "label_bg": bg_id}
                if source == target:
                    ids["arrow"] = arrow_id
                self.edge_items[edge_key] = ids
                self.edge_transitions[edge_key] = transition
                self.transition_groups[transition] = edge_key
                self._update_edge_label(edge_key)

    def _draw_nodes(self, machine: TuringMachine) -> None:
        
        radius = self._node_radius
        for state in sorted(machine.states):
            x, y = self.positions[state]
            node_tag = f"node:{state}"
            outer = self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, fill=self.COLORS["canvas"], outline=self.COLORS["border"], width=1.5, tags=("node", node_tag))
            inner = 0
            if state in machine.accept_states:
                inner = self.canvas.create_oval(x-radius+5, y-radius+5, x+radius-5, y+radius-5, fill="", outline=self.COLORS["green"], width=1.2, tags=("node", node_tag))
            text = self.canvas.create_text(x, y, text=state, fill=self.COLORS["ink"], font=("Segoe UI", 10, "bold"), tags=("node", node_tag))
            start = 0
            if state == machine.start_state:
                start = self.canvas.create_line(x-radius-34, y, x-radius-3, y, fill=self.COLORS["muted"], width=1.5, arrow=tk.LAST, tags=("node", node_tag))
            self.node_items[state] = {"outer": outer, "inner": inner, "text": text, "start": start}

    def _node_clicked(self, state: str) -> None:
        if self._dragged:
            return
        previous = self.selected_state
        self.selected_state = state
        self.edge_override = None
        self._refresh_node(previous)
        self._refresh_node(state)
        for pair in self.edge_items:
            if previous in pair or state in pair:
                self._refresh_edge(pair)
        self._show_inspector(state)

    def _edge_clicked(self, pair: tuple[str, str, int], transition: tuple[str, str, str, str, str] | None = None) -> None:
        if self._dragged:
            return
        old_edge = self.edge_override
        self.edge_override = pair
        self._refresh_edge(self.current_edge)
        self._refresh_edge(old_edge)
        self._refresh_edge(pair)
        if transition is not None:
            if self.selected_state == transition[0]:
                self.in_table.clear_selection()
                index = self.outgoing[transition[0]].index(transition)
                self.out_table.select(index)
            elif self.selected_state == transition[4]:
                self.out_table.clear_selection()
                index = self.incoming[transition[4]].index(transition)
                self.in_table.select(index)
        else:
            selected = self.edge_transitions.get(pair)
            if selected:
                if self.selected_state == selected[0]:
                    self.in_table.clear_selection()
                    index = self.outgoing[selected[0]].index(selected)
                    self.out_table.select(index)
                elif self.selected_state == selected[4]:
                    self.out_table.clear_selection()
                    index = self.incoming[selected[4]].index(selected)
                    self.in_table.select(index)
        self._show_inspector(self.selected_state or self.current_state)

    def _refresh_node(self, state: str | None) -> None:
        if state is None or state not in self.node_items:
            return
        items = self.node_items[state]
        current = state == self.current_state
        selected = state == self.selected_state
        if self.outcome == Status.REJECT and current:
            fill, outline = self.COLORS["red_fill"], self.COLORS["red"]
        elif self.outcome == Status.UNKNOWN and current:
            fill, outline = self.COLORS["amber_fill"], self.COLORS["amber"]
        elif self.outcome == Status.ACCEPT and current:
            fill, outline = self.COLORS["green_fill"], self.COLORS["green"]
        elif current:
            fill, outline = self.COLORS["blue_fill"], self.COLORS["blue"]
        else:
            fill, outline = self.COLORS["canvas"], (self.COLORS["blue"] if selected else self.COLORS["border"])
        self.canvas.itemconfigure(items["outer"], fill=fill, outline=outline, width=2 if current or selected else 1.4)
        if items["inner"]:
            self.canvas.itemconfigure(items["inner"], outline=(self.COLORS["green"] if state in (self.machine.accept_states if self.machine else ()) else outline))
        self.canvas.itemconfigure(items["text"], fill=self.COLORS["ink"])

    def _refresh_edge(self, pair: tuple[str, str, int] | None) -> None:
        if pair is None or pair not in self.edge_items:
            return
        active = pair == self.current_edge or pair == self.edge_override
        related = self.selected_state in pair[:2] or pair == self.hovered_edge
        color = self.COLORS["blue"] if active or related else self.COLORS["border"]
        width = 3 if active else (2 if related else 1.4)
        self.canvas.itemconfigure(self.edge_items[pair]["line"], fill=color, width=width)
        if "arrow" in self.edge_items[pair]:
            self.canvas.itemconfigure(self.edge_items[pair]["arrow"], fill=color, width=width)
        self.canvas.itemconfigure(self.edge_items[pair]["label"], fill=(self.COLORS["blue"] if active or related else self.COLORS["muted"]), font=("Consolas", 9, "bold") if active or related else ("Consolas", 9))
        self._update_edge_label(pair)

    def _update_edge_label(self, pair: tuple[str, str, int]) -> None:
        items = self.edge_items.get(pair)
        if not items:
            return
        active = pair == self.current_edge or pair == self.edge_override
        visible = self.label_mode == "Tất cả" or active or (
            self.label_mode == "Tự động" and (pair == self.hovered_edge or self.selected_state in pair[:2])
        )
        state = "normal" if visible else "hidden"
        self.canvas.itemconfigure(items["label"], state=state)
        if items.get("label_bg"):
            self.canvas.itemconfigure(items["label_bg"], state=state)

    def _canvas_motion(self, event: tk.Event) -> None:
        item = self.canvas.find_withtag("current")
        tags = self.canvas.gettags(item[0]) if item else ()
        pair: tuple[str, str, int] | None = None
        for tag in tags:
            if tag.startswith("edge:"):
                _, source, target, lane = tag.split(":", 3)
                pair = (source, target, int(lane))
                break
        if pair == self.hovered_edge:
            return
        previous = self.hovered_edge
        self.hovered_edge = pair
        self._refresh_edge(previous)
        self._refresh_edge(pair)

    def apply_step(self, record: StepRecord, status: str = Status.RUNNING) -> None:
        
        old_state, old_edge = self.current_state, self.current_edge
        self.current_state = record.state_after
        if self.selected_state is None:
            self.selected_state = record.state_after
        self.current_edge = self.transition_groups.get((record.state_before, record.read_symbol, record.write_symbol, record.direction, record.state_after))
        self.edge_override = None
        self.outcome = status
        self._refresh_node(old_state)
        self._refresh_node(self.current_state)
        self._refresh_edge(old_edge)
        self._refresh_edge(self.current_edge)
        self._show_inspector(self.selected_state or self.current_state)

    def set_outcome(self, status: str, state: str | None = None) -> None:
        
        old = self.current_state
        if state is not None:
            self.current_state = state
        self.outcome = status
        self._refresh_node(old)
        self._refresh_node(self.selected_state)
        self._refresh_node(self.current_state)
        self._show_inspector(self.selected_state or self.current_state)

    def reset(self) -> None:
        
        if self.machine is None:
            return
        old_state, old_edge = self.current_state, self.current_edge
        old_selected = self.selected_state
        self.current_state = self.machine.start_state
        self.selected_state = self.machine.start_state
        self.current_edge = None
        self.edge_override = None
        self.outcome = Status.RUNNING
        self._refresh_node(old_state)
        self._refresh_node(old_selected)
        self._refresh_node(self.current_state)
        self._refresh_edge(old_edge)
        self._show_inspector(self.current_state)

    def _show_inspector(self, state: str | None) -> None:
        
        if self.machine is None or state is None:
            self._inspected_state = state
            self.out_table.set_records([])
            self.in_table.set_records([])
            self.state_name_var.set("—")
            self.state_meta_var.set("")
            return
        flags = []
        if state == self.machine.start_state:
            flags.append("Start")
        if state in self.machine.accept_states:
            flags.append("Final")
        if state == self.current_state:
            flags.append(self.outcome)
        self.state_meta_var.set(" · ".join(flags))
        if state == self._inspected_state:
            return
        self._inspected_state = state
        self.state_name_var.set(state)
        self.out_table.set_records(self.outgoing[state])
        self.in_table.set_records(self.incoming[state])
        self._resize_inspector(self.inspector.winfo_width(), self.inspector.winfo_height())

    def _out_selected(self, transition: tuple[str, str, str, str, str]) -> None:
        if self.machine is None or self.selected_state is None:
            return
        self._edge_clicked(self.transition_groups[transition], transition)

    def _in_selected(self, transition: tuple[str, str, str, str, str]) -> None:
        if self.machine is None or self.selected_state is None:
            return
        self._edge_clicked(self.transition_groups[transition], transition)

    def _search(self, _event: tk.Event | None = None) -> None:
        
        name = self.search_var.get().strip()
        if name not in self.positions:
            self.search_entry.configure(foreground=self.COLORS["red"])
            return
        self.search_entry.configure(foreground=self.COLORS["ink"])
        previous = self.selected_state
        self.selected_state = name
        self._refresh_node(previous)
        self._refresh_node(name)
        for edge_key in self.edge_items:
            if previous in edge_key[:2] or name in edge_key[:2]:
                self._refresh_edge(edge_key)
        self._show_inspector(name)
        self._focus_state(name)

    def _focus_selected(self) -> None:
        if self.selected_state:
            self._focus_state(self.selected_state)

    def _focus_state(self, name: str) -> None:
        x, y = self.positions[name]
        bbox = self.canvas.bbox("all") or (0, 0, 1, 1)
        self.canvas.xview_moveto(max(0.0, (x-self.canvas.winfo_width()/2-bbox[0]) / max(1, bbox[2]-bbox[0])))
        self.canvas.yview_moveto(max(0.0, (y-self.canvas.winfo_height()/2-bbox[1]) / max(1, bbox[3]-bbox[1])))

    def fit(self) -> None:
        
        if not self.positions:
            return
        bbox = self.canvas.bbox("all")
        if not bbox:
            return
        width, height = max(100, self.canvas.winfo_width()-24), max(100, self.canvas.winfo_height()-24)
        scale = min(1.0, width/max(1, bbox[2]-bbox[0]), height/max(1, bbox[3]-bbox[1]))
        if scale <= 0:
            return
        self.canvas.scale("all", bbox[0], bbox[1], scale, scale)
        self._scale_positions(bbox[0], bbox[1], scale)
        self._scale_styles(scale)
        self.zoom *= scale
        self._needs_fit = False
        self._set_scrollregion()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def _zoom_by(self, factor: float) -> None:
        
        center_x = self.canvas.canvasx(self.canvas.winfo_width()/2)
        center_y = self.canvas.canvasy(self.canvas.winfo_height()/2)
        self.canvas.scale("all", center_x, center_y, factor, factor)
        self._scale_positions(center_x, center_y, factor)
        self._scale_styles(factor)
        self.zoom *= factor
        self._set_scrollregion()

    def _on_canvas_map(self, _event: tk.Event) -> None:
        if self._needs_fit:
            self.after_idle(self.fit)

    def _scale_positions(self, origin_x: float, origin_y: float, factor: float) -> None:
        
        self.positions = {
            state: (origin_x + (x-origin_x)*factor, origin_y + (y-origin_y)*factor)
            for state, (x, y) in self.positions.items()
        }

    def _scale_styles(self, factor: float) -> None:
        
        text_items = [items["text"] for items in self.node_items.values()]
        text_items.extend(items["label"] for items in self.edge_items.values())
        text_items.extend(self.canvas.find_withtag("unreachable-title"))
        for item in text_items:
            current = self.canvas.itemcget(item, "font")
            if current:
                font = tkfont.Font(self.canvas, font=current)
                size = int(font.cget("size"))
                size = max(6, round(size * factor)) if size > 0 else -max(8, round(abs(size) * factor))
                self.canvas.itemconfigure(item, font=(font.cget("family"), size, font.cget("weight")))
        for items in self.edge_items.values():
            for key in ("line", "arrow"):
                item = items.get(key)
                if item:
                    width = float(self.canvas.itemcget(item, "width") or 1.0)
                    self.canvas.itemconfigure(item, width=max(0.7, width * factor))

    def _set_scrollregion(self) -> None:
        bbox = self.canvas.bbox("all")
        if bbox:
            pad = 40
            self.canvas.configure(scrollregion=(bbox[0]-pad, bbox[1]-pad, bbox[2]+pad, bbox[3]+pad))

    def _pan_start(self, event: tk.Event) -> None:
        self._drag_origin = (event.x, event.y)
        self._dragged = False
        self.canvas.scan_mark(event.x, event.y)

    def _pan_move(self, event: tk.Event) -> None:
        if self._drag_origin and (abs(event.x-self._drag_origin[0]) > 3 or abs(event.y-self._drag_origin[1]) > 3):
            self._dragged = True
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def _canvas_click(self, event: tk.Event) -> None:
        if not self._dragged:
            item = self.canvas.find_withtag("current")
            tags = self.canvas.gettags(item[0]) if item else ()
            for tag in tags:
                if tag.startswith("node:"):
                    self._node_clicked(tag[5:])
                    break
                if tag.startswith("edge:"):
                    _, source, target, lane = tag.split(":", 3)
                    self._edge_clicked((source, target, int(lane)))
                    break
        self._drag_origin = None
        self._dragged = False
    def _mouse_wheel(self, event: tk.Event) -> str:
        self._zoom_by(1.1 if event.delta > 0 else 0.9)
        return "break"
