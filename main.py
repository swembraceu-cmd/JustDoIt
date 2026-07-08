"""JustDoIt - native Tkinter implementation optimized for Linux/UOS."""

from datetime import date, datetime
import os
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, ttk

import storage
from dialogs import CategoryDialog, TodoDialog

T = {
    "bg": "#F5F7FB",
    "panel": "#FFFFFF",
    "side": "#F8FAFE",
    "soft": "#F4F7FC",
    "tint": "#EAF2FF",
    "line": "#CBD5E1",
    "text": "#111827",
    "sub": "#475569",
    "muted": "#64748B",
    "primary": "#1D73F8",
    "hover": "#155FDB",
    "ok": "#16A56C",
    "bad": "#F04452",
    "badbg": "#FFE8EA",
    "warn": "#F97316",
    "purple": "#7C3AED",
    "purplebg": "#EFE8FF",
}

PRIORITY = {
    "紧急": ("↑ 急", "#F04452", "#FFE8EA", 0),
    "高": ("↑ 高", "#F04452", "#FFE8EA", 1),
    "中": ("↓ 中", "#F97316", "#FFF1E6", 2),
    "普通": ("↓ 中", "#F97316", "#FFF1E6", 2),
    "低": ("↓ 低", "#16A56C", "#DFF7ED", 3),
}

CATEGORY = {
    "工作": ("■", "#1D73F8", "#EAF2FF"),
    "学习": ("◆", "#16A56C", "#DFF7ED"),
    "生活": ("⌂", "#F97316", "#FFF1E6"),
    "运动健康": ("♥", "#EC4899", "#FCE7F3"),
    "财务": ("▣", "#06B6D4", "#E0F7FB"),
    "其他": ("•", "#64748B", "#EEF2F7"),
}

NAV = [
    ("important", "★", "重要"),
    ("planned", "▣", "进行中"),
    ("completed", "✓", "已完成"),
    ("all", "☷", "所有任务"),
]


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class SlimScrollbar(tk.Canvas):
    def __init__(self, master, command=None, bg=None, **kwargs):
        super().__init__(master, width=10, bg=bg or T["panel"], bd=0, highlightthickness=0, **kwargs)
        self.command = command
        self.first = 0.0
        self.last = 1.0
        self.hover = False
        self.drag_y = 0
        self.drag_first = 0.0
        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._press)
        self.bind("<B1-Motion>", self._drag)

    def set(self, first, last):
        self.first = max(0.0, min(float(first), 1.0))
        self.last = max(self.first, min(float(last), 1.0))
        self.redraw()

    def _metrics(self):
        height = max(self.winfo_height(), 1)
        width = max(self.winfo_width(), 10)
        span = max(0.001, min(self.last - self.first, 1.0))
        track_pad = 3
        track_h = max(height - track_pad * 2, 1)
        thumb_h = min(track_h, max(44, int(span * track_h)))
        travel = max(track_h - thumb_h, 1)
        return height, width, span, track_pad, thumb_h, travel

    def redraw(self):
        self.delete("all")
        _height, width, span, track_pad, thumb_h, travel = self._metrics()
        if span >= 0.999:
            return
        max_first = max(1.0 - span, 0.001)
        y1 = track_pad + int(round((self.first / max_first) * travel))
        y1 = max(track_pad, min(y1, track_pad + travel))
        y2 = y1 + thumb_h
        color = "#9BAEC8" if self.hover else "#C8D3E3"
        self._round_rect(3, y1, width - 3, y2, 4, fill=color, outline="")

    def _round_rect(self, x1, y1, x2, y2, radius, **kwargs):
        radius = max(0, min(radius, int((x2 - x1) / 2), int((y2 - y1) / 2)))
        points = [
            x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
            x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
            x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, splinesteps=10, **kwargs)

    def _enter(self, _event):
        self.hover = True
        self.configure(cursor="hand2")
        self.redraw()

    def _leave(self, _event):
        self.hover = False
        self.configure(cursor="")
        self.redraw()

    def _press(self, event):
        self.drag_y = event.y
        self.drag_first = self.first
        self._move_to_pointer(event.y)

    def _drag(self, event):
        _height, _width, span, _track_pad, _thumb_h, travel = self._metrics()
        max_first = max(1.0 - span, 0.001)
        delta = ((event.y - self.drag_y) / travel) * max_first
        self._moveto(self.drag_first + delta)

    def _move_to_pointer(self, y):
        _height, _width, span, track_pad, thumb_h, travel = self._metrics()
        max_first = max(1.0 - span, 0.001)
        target = ((y - track_pad - thumb_h / 2) / travel) * max_first
        self._moveto(target)

    def _moveto(self, value):
        value = max(0.0, min(float(value), 1.0))
        if self.command:
            self.command("moveto", value)


class ToDoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JustDoIt")
        self.geometry("1280x800")
        self.minsize(1080, 680)
        self.configure(bg=T["bg"])
        self._apply_icon()
        self._setup_fonts()

        self.data = storage.load_data()
        storage.save_data(self.data)
        self.view = "planned"
        self.selected = self.data["items"][0]["id"] if self.data["items"] else None
        self.search_var = tk.StringVar()
        self.search_job = None
        self.list_items = []
        self.row_bounds = []
        self.side_signature = None
        self.list_signature = None
        self.info_signature = None

        self._build()
        self.search_var.trace_add("write", lambda *_: self.schedule_search())
        self.refresh()

    def _apply_icon(self):
        icon = resource_path("justdoit.ico")
        if os.path.exists(icon):
            try:
                self.iconbitmap(icon)
            except tk.TclError:
                pass

    def _setup_fonts(self):
        families = set(tkfont.families(self))
        family = next((name for name in ("Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Micro Hei", "Microsoft YaHei UI", "Arial") if name in families), "TkDefaultFont")
        self.font = (family, 11)
        self.font_small = (family, 10)
        self.font_bold = (family, 11, "bold")
        self.font_title = (family, 17, "bold")
        self.font_big = (family, 19, "bold")
        self.font_obj = tkfont.Font(family=family, size=11)
        self.font_small_obj = tkfont.Font(family=family, size=10)
        self.font_bold_obj = tkfont.Font(family=family, size=11, weight="bold")

    def _build(self):
        self.top = tk.Frame(self, bg="#F8FAFE", height=66)
        self.top.pack(fill="x")
        self.top.pack_propagate(False)

        brand = tk.Frame(self.top, bg="#F8FAFE")
        brand.pack(side="left", padx=18, fill="y")
        tk.Label(brand, text="✓", width=2, bg=T["primary"], fg="white", font=("Arial", 16, "bold")).pack(side="left", pady=18)
        tk.Label(brand, text="JustDoIt", bg="#F8FAFE", fg=T["text"], font=("Microsoft YaHei UI", 13, "bold")).pack(side="left", padx=(12, 22))

        search_box = tk.Frame(self.top, bg="#F8FAFE")
        search_box.pack(side="left", padx=(220, 0), pady=14)
        search_icon = tk.Canvas(search_box, width=18, height=18, bg="#F8FAFE", bd=0, highlightthickness=0)
        search_icon.create_oval(3, 3, 12, 12, outline=T["muted"], width=2)
        search_icon.create_line(11, 11, 16, 16, fill=T["muted"], width=2, capstyle="round")
        search_icon.pack(side="left", padx=(0, 6))
        self.search_entry = ttk.Entry(search_box, textvariable=self.search_var, width=34, font=self.font)
        self.search_entry.pack(side="left", ipady=4)

        self.add_button = tk.Button(self.top, text="＋ 添加任务", command=self.add_task, bg=T["primary"], fg="white", activebackground=T["hover"], activeforeground="white", bd=0, padx=18, pady=9, font=self.font_bold)
        self.add_button.pack(side="left", padx=(80, 0), pady=14)

        body = tk.Frame(self, bg=T["bg"])
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        body.grid_columnconfigure(0, minsize=340)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.side = tk.Frame(body, bg=T["side"], width=340, highlightthickness=1, highlightbackground=T["line"])
        self.side.grid(row=0, column=0, sticky="nsew", padx=(0, 2))
        self.side.grid_propagate(False)

        self.mid = tk.Frame(body, bg=T["panel"], highlightthickness=1, highlightbackground=T["line"])
        self.mid.grid(row=0, column=1, sticky="nsew")

        self.info = tk.Frame(body, bg=T["panel"], width=430, highlightthickness=1, highlightbackground=T["line"])
        self.info.grid(row=0, column=2, sticky="nse", padx=(10, 0))
        self.info.grid_propagate(False)

        self.nav_frame = tk.Frame(self.side, bg=T["side"])
        self.nav_frame.pack(fill="x", padx=10, pady=(14, 10))
        tk.Frame(self.side, bg=T["line"], height=1).pack(fill="x", padx=18, pady=(2, 12))
        cat_head = tk.Frame(self.side, bg=T["side"])
        cat_head.pack(fill="x", padx=18, pady=(0, 8))
        tk.Label(cat_head, text="分类项目", bg=T["side"], fg=T["muted"], font=self.font_bold).pack(side="left")
        tk.Button(cat_head, text="＋", command=self.open_categories, bd=0, bg=T["side"], fg=T["primary"], activebackground=T["tint"], font=("Arial", 15, "bold")).pack(side="right")
        self.cat_frame = tk.Frame(self.side, bg=T["side"])
        self.cat_frame.pack(fill="x", padx=10)

        header = tk.Frame(self.mid, bg=T["panel"])
        header.pack(fill="x", padx=24, pady=(24, 12))
        left = tk.Frame(header, bg=T["panel"])
        left.pack(side="left", fill="x", expand=True)
        self.heading = tk.Label(left, text="进行中", bg=T["panel"], fg=T["text"], anchor="w", font=self.font_title)
        self.heading.pack(anchor="w")
        progress_row = tk.Frame(left, bg=T["panel"])
        progress_row.pack(anchor="w", pady=(10, 0))
        self.progress_text = tk.Label(progress_row, text="完成 0 / 0", bg=T["panel"], fg=T["sub"], font=self.font)
        self.progress_text.pack(side="left")
        self.progress = ttk.Progressbar(progress_row, length=160, mode="determinate")
        self.progress.pack(side="left", padx=(14, 0))
        self.clear_button = tk.Button(header, text="清空", command=self.clear_completed, bg=T["badbg"], fg=T["bad"], bd=0, padx=18, pady=8, font=self.font_bold)

        self.list_wrap = tk.Frame(self.mid, bg=T["panel"])
        self.list_wrap.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        self.canvas = tk.Canvas(self.list_wrap, bg=T["panel"], bd=0, highlightthickness=0)
        self.scrollbar = SlimScrollbar(self.list_wrap, command=self.canvas.yview, bg=T["panel"])
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<MouseWheel>", self.on_mousewheel)
        self.canvas.bind("<Button-4>", self.on_mousewheel)
        self.canvas.bind("<Button-5>", self.on_mousewheel)
        self.canvas.bind("<Configure>", lambda _e: self.draw_list())
        for widget in (self.list_wrap, self.canvas, self.scrollbar):
            widget.bind("<Enter>", self.enable_list_scroll)
            widget.bind("<Leave>", self.schedule_disable_list_scroll)

    def schedule_search(self):
        if self.search_job:
            self.after_cancel(self.search_job)
        self.search_job = self.after(220, self._search_refresh)

    def _search_refresh(self):
        self.search_job = None
        self.list_signature = None
        self.refresh_content()

    def refresh(self):
        self.render_side()
        self.render_middle()
        self.render_info()

    def refresh_content(self):
        self.render_middle()
        self.render_info()

    def render_side(self):
        nav_counts = tuple((k, len(self.items_for(k, search=False))) for k, _, _ in NAV)
        cat_counts = tuple((c, sum(1 for item in self.data["items"] if item.get("category") == c and not item.get("completed"))) for c in self.data["categories"])
        sig = (self.view, nav_counts, cat_counts)
        if sig == self.side_signature:
            return
        self.side_signature = sig
        for child in self.nav_frame.winfo_children():
            child.destroy()
        count_map = dict(nav_counts)
        for key, icon, label in NAV:
            self.nav_button(key, icon, label, count_map[key])
        for child in self.cat_frame.winfo_children():
            child.destroy()
        for cat, count in cat_counts:
            self.category_button(cat, count)

    def nav_button(self, key, icon, label, count):
        active = self.view == key
        bg = T["tint"] if active else T["side"]
        fg = T["primary"] if active else T["text"]
        row = tk.Frame(self.nav_frame, bg=bg, height=40)
        row.pack(fill="x", pady=2)
        row.pack_propagate(False)
        tk.Label(row, text=f"{icon}  {label}", bg=bg, fg=fg, anchor="w", font=self.font_bold if active else self.font).pack(side="left", fill="both", expand=True, padx=14)
        tk.Label(row, text=str(count), bg=bg, fg=T["primary"] if active else T["sub"], font=self.font_small).pack(side="right", padx=14)
        self.bind_click(row, lambda _e, v=key: self.select_view(v))

    def category_button(self, cat, count):
        active = self.view == f"cat:{cat}"
        _icon, color, _icon_bg = CATEGORY.get(cat, CATEGORY["其他"])
        bg = T["tint"] if active else T["side"]
        row = tk.Frame(self.cat_frame, bg=bg, height=36)
        row.pack(fill="x", pady=2)
        row.pack_propagate(False)
        dot = tk.Canvas(row, width=18, height=18, bg=bg, bd=0, highlightthickness=0)
        dot.create_oval(5, 5, 13, 13, fill=color, outline=color)
        dot.pack(side="left", padx=(12, 6))
        tk.Label(row, text=cat, bg=bg, fg=T["text"], anchor="w", font=self.font_bold if active else self.font).pack(side="left", fill="x", expand=True)
        tk.Label(row, text=str(count), bg=bg, fg=T["sub"], font=self.font_small).pack(side="right", padx=10)
        self.bind_click(row, lambda _e, v=f"cat:{cat}": self.select_view(v))

    def bind_click(self, widget, command):
        widget.bind("<Button-1>", command)
        widget.configure(cursor="hand2")
        for child in widget.winfo_children():
            child.bind("<Button-1>", command)
            child.configure(cursor="hand2")

    def render_middle(self):
        items = self.current_items()
        if self.selected and not any(item["id"] == self.selected for item in self.data["items"]):
            self.selected = None
        if items and (not self.selected or not any(item["id"] == self.selected for item in items)):
            self.selected = items[0]["id"]

        self.heading.configure(text=self.view_title())
        scope = self.items_for(self.view, search=False)
        done = sum(1 for item in scope if item.get("completed"))
        total = len(scope)
        self.progress_text.configure(text=f"完成 {done} / {total}")
        self.progress.configure(value=(done / total * 100) if total else 0)
        if self.view == "completed":
            self.clear_button.pack(side="right", padx=(8, 0))
        else:
            self.clear_button.pack_forget()

        sig = (self.view, self.search_var.get().strip(), self.selected, tuple((i.get("id"), i.get("title"), i.get("category"), i.get("priority"), i.get("due_date"), i.get("completed"), i.get("updated_at")) for i in items))
        if sig == self.list_signature:
            return
        self.list_signature = sig
        self.list_items = items
        self.draw_list()

    def rounded_rect(self, x1, y1, x2, y2, radius=12, **kwargs):
        radius = max(0, min(radius, int((x2 - x1) / 2), int((y2 - y1) / 2)))
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
        ]
        return self.canvas.create_polygon(points, smooth=True, splinesteps=12, **kwargs)
    def draw_list(self):
        if not hasattr(self, "canvas"):
            return
        self.canvas.delete("all")
        self.row_bounds = []
        width = max(self.canvas.winfo_width() - 2, 420)
        row_h = 92
        y = 8
        if not self.list_items:
            self.rounded_rect(2, 28, width - 14, 150, 16, fill=T["soft"], outline="")
            self.canvas.create_text(width / 2, 76, text="暂无任务", fill=T["text"], font=self.font_title)
            self.canvas.create_text(width / 2, 108, text="添加一条任务后，它会出现在这里。", fill=T["sub"], font=self.font)
            self.canvas.configure(scrollregion=(0, 0, width, 180))
            return
        for item in self.list_items:
            self.draw_row(item, y, width - 10, row_h)
            y += row_h + 10
        self.canvas.configure(scrollregion=(0, 0, width, y + 8))

    def ellipsize(self, text, max_width, font_obj):
        if font_obj.measure(text) <= max_width:
            return text
        suffix = "..."
        available = max_width - font_obj.measure(suffix)
        if available <= 0:
            return suffix
        trimmed = text
        while trimmed and font_obj.measure(trimmed) > available:
            trimmed = trimmed[:-1]
        return trimmed.rstrip() + suffix
    def draw_row(self, item, y, width, height):
        item_id = item["id"]
        selected = item_id == self.selected
        completed = item.get("completed", False)
        fill = "#F3F8FF" if selected else "#FFFFFF"
        outline = T["primary"] if selected else "#D3DCE8"
        self.rounded_rect(2, y, width, y + height, 12, fill=fill, outline=outline, width=2 if selected else 1)
        self.row_bounds.append((y, y + height, item_id))

        cb_x = 24
        cb_y = y + 37
        self.rounded_rect(cb_x, cb_y, cb_x + 18, cb_y + 18, 4, outline=T["primary"] if completed else T["muted"], fill=T["primary"] if completed else fill, width=2, tags=(f"toggle:{item_id}",))
        if completed:
            self.canvas.create_text(cb_x + 9, cb_y + 9, text="✓", fill="white", font=("Arial", 10, "bold"), tags=(f"toggle:{item_id}",))

        edit_x = width - 34
        title = item.get("title", "未命名任务")
        title_text = self.ellipsize(title, max(140, edit_x - 96), self.font_bold_obj)
        self.canvas.create_text(62, y + 28, text=title_text, anchor="w", fill=T["muted"] if completed else T["text"], font=self.font_bold, tags=(f"row:{item_id}",))
        if completed:
            strike_w = min(self.font_bold_obj.measure(title_text), max(140, edit_x - 96))
            self.canvas.create_line(62, y + 29, 62 + strike_w, y + 29, fill=T["muted"], tags=(f"row:{item_id}",))
        self.canvas.create_text(edit_x, y + 28, text="编辑", fill=T["primary"], font=self.font_bold, tags=(f"edit:{item_id}",))

        meta_y = y + 54
        cat_x = 62
        pri_x = cat_x + 84
        due_x = pri_x + 86
        category = item.get("category", "其他")
        _, cat_color, cat_bg = CATEGORY.get(category, CATEGORY["其他"])
        self.draw_pill(cat_x, meta_y, category, cat_color, cat_bg, 72)
        pri_label, pri_color, pri_bg, _ = PRIORITY.get(item.get("priority", "中"), PRIORITY["中"])
        self.draw_pill(pri_x, meta_y, pri_label, pri_color, pri_bg, 60)
        due = self.due_text(item, "未设置")
        self.canvas.create_text(due_x, meta_y + 13, text=due, anchor="w", fill=T["bad"] if self.is_overdue(item) and not completed else T["sub"], font=self.font_small)

    def draw_pill(self, x, y, text, fg, bg, width):
        self.rounded_rect(x, y, x + width, y + 26, 8, fill=bg, outline="#FFFFFF")
        self.canvas.create_text(x + width / 2, y + 13, text=text, fill=fg, font=self.font_small)

    def on_canvas_click(self, event):
        current = self.canvas.find_withtag("current")
        if current:
            tags = self.canvas.gettags(current[0])
            for tag in tags:
                if tag.startswith("toggle:"):
                    self.toggle_task(tag.split(":", 1)[1])
                    return
                if tag.startswith("edit:"):
                    self.edit_task_by_id(tag.split(":", 1)[1])
                    return
                if tag.startswith("row:"):
                    self.select_item(tag.split(":", 1)[1])
                    return
        for top, bottom, item_id in self.row_bounds:
            if top <= event.y <= bottom:
                self.select_item(item_id)
                return

    def enable_list_scroll(self, _event=None):
        self.bind_all("<MouseWheel>", self.on_mousewheel)
        self.bind_all("<Button-4>", self.on_mousewheel)
        self.bind_all("<Button-5>", self.on_mousewheel)

    def schedule_disable_list_scroll(self, _event=None):
        self.after(80, self.disable_list_scroll_if_outside)

    def pointer_in_list(self):
        if not hasattr(self, "list_wrap"):
            return False
        x, y = self.winfo_pointerxy()
        left = self.list_wrap.winfo_rootx()
        top = self.list_wrap.winfo_rooty()
        right = left + self.list_wrap.winfo_width()
        bottom = top + self.list_wrap.winfo_height()
        return left <= x <= right and top <= y <= bottom

    def disable_list_scroll_if_outside(self):
        if self.pointer_in_list():
            return
        self.unbind_all("<MouseWheel>")
        self.unbind_all("<Button-4>")
        self.unbind_all("<Button-5>")

    def on_mousewheel(self, event):
        if not self.pointer_in_list():
            return
        if getattr(event, "num", None) == 4:
            self.canvas.yview_scroll(-3, "units")
            return
        if getattr(event, "num", None) == 5:
            self.canvas.yview_scroll(3, "units")
            return
        delta = getattr(event, "delta", 0)
        if not delta:
            return
        steps = int(-delta / 120)
        if steps == 0:
            steps = -1 if delta > 0 else 1
        self.canvas.yview_scroll(steps * 3, "units")

    def render_info(self):
        item = self.chosen()
        sig = None if not item else (item.get("id"), item.get("title"), item.get("category"), item.get("priority"), item.get("due_date"), item.get("completed"), item.get("notes"), tuple(item.get("tags", [])), item.get("updated_at"))
        if sig == self.info_signature:
            return
        self.info_signature = sig
        for child in self.info.winfo_children():
            child.destroy()
        if not item:
            tk.Label(self.info, text="选择一个任务", bg=T["panel"], fg=T["text"], font=self.font_title).pack(anchor="w", padx=24, pady=(34, 8))
            tk.Label(self.info, text="任务详情和备注会显示在这里。", bg=T["panel"], fg=T["sub"], font=self.font, wraplength=280, justify="left").pack(anchor="w", padx=24)
            return

        head = tk.Frame(self.info, bg=T["panel"])
        head.pack(fill="x", padx=22, pady=(24, 10))
        self.info_pill(head, item.get("category", "其他"), *CATEGORY.get(item.get("category"), CATEGORY["其他"])[1:]).pack(side="left")
        tk.Button(head, text="编辑", command=lambda: self.edit_task(item), bg=T["panel"], fg=T["primary"], bd=0, font=self.font_bold).pack(side="right")
        tk.Label(self.info, text=item.get("title", "未命名任务"), bg=T["panel"], fg=T["text"], font=self.font_title, wraplength=370, justify="left").pack(fill="x", padx=22, pady=(4, 18), anchor="w")

        self.info_separator()
        self.info_section("任务属性")
        self.info_line("优先级", self.priority_text(item), PRIORITY.get(item.get("priority", "中"), PRIORITY["中"])[1])
        self.info_line("截止日期", self.due_text(item, "未设置"), None)

        self.info_separator()
        self.info_section("标签")
        tag_row = tk.Frame(self.info, bg=T["panel"])
        tag_row.pack(fill="x", padx=22, pady=(0, 12))
        for tag in (item.get("tags") or ["无标签"])[:4]:
            self.info_pill(tag_row, tag, T["purple"], T["purplebg"]).pack(side="left", padx=(0, 6))

        self.info_separator()
        self.info_section("备注")
        note = tk.Label(self.info, text=item.get("notes") or "暂无备注。", bg="#FBFCFE", fg=T["text"] if item.get("notes") else T["muted"], font=self.font, wraplength=350, justify="left", anchor="nw", padx=12, pady=12)
        note.pack(fill="x", padx=22, pady=(0, 12))

        bottom = tk.Frame(self.info, bg="#FBFCFE", height=86)
        bottom.pack(side="bottom", fill="x")
        bottom.pack_propagate(False)
        bottom.grid_columnconfigure(0, weight=1)
        bottom.grid_columnconfigure(1, minsize=104)
        time_box = tk.Frame(bottom, bg="#FBFCFE")
        time_box.grid(row=0, column=0, sticky="nsew", padx=(22, 8), pady=(14, 10))
        tk.Label(time_box, text=f"创建于 {item.get('created_at', '-')}", bg="#FBFCFE", fg=T["sub"], font=self.font_small, anchor="w").pack(fill="x", pady=(0, 4))
        tk.Label(time_box, text=f"更新于 {item.get('updated_at', '-')}", bg="#FBFCFE", fg=T["sub"], font=self.font_small, anchor="w").pack(fill="x")
        tk.Button(bottom, text="删除", command=lambda: self.delete_task(item["id"]), bg=T["bad"], fg="white", activebackground="#D62F3E", activeforeground="white", bd=0, width=7, pady=9, font=self.font_bold).grid(row=0, column=1, sticky="e", padx=(6, 22), pady=20)

    def info_separator(self):
        tk.Frame(self.info, bg=T["line"], height=1).pack(fill="x", padx=22, pady=(2, 14))

    def info_section(self, title):
        tk.Label(self.info, text=title, bg=T["panel"], fg=T["sub"], font=self.font_bold).pack(anchor="w", padx=22, pady=(0, 8))
    def info_pill(self, parent, text, fg, bg):
        return tk.Label(parent, text=text, bg=bg, fg=fg, font=self.font_small, padx=10, pady=4)

    def info_line(self, label, value, color):
        row = tk.Frame(self.info, bg=T["panel"])
        row.pack(fill="x", padx=22, pady=8)
        tk.Label(row, text=label, width=10, anchor="w", bg=T["panel"], fg=T["sub"], font=self.font).pack(side="left")
        tk.Label(row, text=value, anchor="w", bg=T["panel"], fg=color or T["text"], font=self.font_bold if color else self.font).pack(side="left", fill="x", expand=True)

    def items_for(self, view, search=True):
        items = list(self.data["items"])
        if view == "important":
            items = [i for i in items if i.get("priority") in ("高", "紧急") and not i.get("completed")]
        elif view == "planned":
            items = [i for i in items if not i.get("completed")]
        elif view == "completed":
            items = [i for i in items if i.get("completed")]
        elif view.startswith("cat:"):
            cat = view.split(":", 1)[1]
            items = [i for i in items if i.get("category") == cat and not i.get("completed")]
        keyword = self.search_var.get().strip().lower() if search else ""
        if keyword:
            items = [i for i in items if keyword in i.get("title", "").lower() or keyword in i.get("category", "").lower() or keyword in i.get("notes", "").lower() or any(keyword in t.lower() for t in i.get("tags", []))]
        return items

    def current_items(self):
        items = self.items_for(self.view, True)
        items.sort(key=lambda i: (i.get("completed", False), self.date_key(i), PRIORITY.get(i.get("priority", "中"), PRIORITY["中"])[3]))
        return items

    def chosen(self):
        return next((i for i in self.data["items"] if i["id"] == self.selected), None)

    def select_view(self, view):
        self.view = view
        self.selected = None
        self.side_signature = None
        self.list_signature = None
        self.info_signature = None
        self.refresh()

    def select_item(self, item_id):
        if item_id == self.selected:
            return
        self.selected = item_id
        self.list_signature = None
        self.info_signature = None
        self.render_middle()
        self.render_info()

    def add_task(self):
        TodoDialog(self, self.data["categories"], on_save=self._add_from_dialog)

    def _add_from_dialog(self, result):
        if not result:
            return
        item = storage.create_item(**result)
        storage.add_item(self.data, item)
        storage.save_data(self.data)
        self.selected = item["id"]
        self.view = "all"
        self.invalidate_all()
        self.refresh()

    def edit_task_by_id(self, item_id):
        item = next((i for i in self.data["items"] if i["id"] == item_id), None)
        if item:
            self.edit_task(item)

    def edit_task(self, item):
        TodoDialog(self, self.data["categories"], item=item, on_save=lambda result: self._edit_from_dialog(item["id"], result))

    def _edit_from_dialog(self, item_id, result):
        if not result:
            return
        storage.update_item(self.data, item_id, result)
        storage.save_data(self.data)
        self.selected = item_id
        self.invalidate_all()
        self.refresh()

    def delete_task(self, item_id):
        if messagebox.askyesno("确认删除", "确定要删除这条任务吗？", parent=self):
            storage.delete_item(self.data, item_id)
            storage.save_data(self.data)
            self.selected = None
            self.invalidate_all()
            self.refresh()

    def toggle_task(self, item_id):
        storage.toggle_item(self.data, item_id)
        storage.save_data(self.data)
        self.selected = item_id
        self.invalidate_all()
        self.refresh()

    def clear_completed(self):
        done = [i for i in self.data["items"] if i.get("completed")]
        if not done:
            messagebox.showinfo("提示", "没有已完成的任务", parent=self)
            return
        if messagebox.askyesno("确认", f"确定要清除 {len(done)} 条已完成任务吗？", parent=self):
            self.data["items"] = [i for i in self.data["items"] if not i.get("completed")]
            storage.save_data(self.data)
            self.selected = None
            self.invalidate_all()
            self.refresh()

    def open_categories(self):
        CategoryDialog(self, self.data, on_change=self._categories_changed)

    def _categories_changed(self):
        storage.save_data(self.data)
        self.invalidate_all()
        self.refresh()

    def invalidate_all(self):
        self.side_signature = None
        self.list_signature = None
        self.info_signature = None

    def view_title(self):
        if self.view.startswith("cat:"):
            return self.view.split(":", 1)[1]
        return {"important": "重要任务", "planned": "进行中", "completed": "已完成", "all": "所有任务"}.get(self.view, "任务")

    def priority_text(self, item):
        return PRIORITY.get(item.get("priority", "中"), PRIORITY["中"])[0]

    def due_text(self, item, empty=""):
        due = item.get("due_date", "")
        if not due:
            return empty
        return "今天" if due == date.today().strftime("%Y-%m-%d") else due

    def date_key(self, item):
        return item.get("due_date") or "9999-12-31"

    def is_overdue(self, item):
        try:
            return bool(item.get("due_date")) and datetime.strptime(item["due_date"], "%Y-%m-%d").date() < date.today()
        except ValueError:
            return False


if __name__ == "__main__":
    app = ToDoApp()
    app.mainloop()






