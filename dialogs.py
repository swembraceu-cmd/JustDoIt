"""Native Tkinter dialogs for JustDoIt."""

from datetime import date
import calendar
import tkinter as tk
from tkinter import messagebox, ttk

import storage

THEME = {
    "bg": "#F5F7FB",
    "surface": "#FFFFFF",
    "soft": "#F3F6FB",
    "border": "#DCE4F0",
    "text": "#111827",
    "sub": "#64748B",
    "primary": "#1D73F8",
    "hover": "#155FDB",
    "bad": "#F04452",
}


class TodoDialog(tk.Toplevel):
    def __init__(self, parent, categories, item=None, on_save=None):
        super().__init__(parent)
        self.parent = parent
        self.categories = categories or ["其他"]
        self.item = item
        self.on_save = on_save
        self.calendar_popup = None
        today = date.today()
        self.calendar_year = today.year
        self.calendar_month = today.month

        self.title("编辑任务" if item else "添加任务")
        self.geometry("560x620")
        self.minsize(520, 580)
        self.resizable(False, False)
        self.configure(bg=THEME["bg"])
        self._center(parent, 560, 620)
        self._build()
        if item:
            self._fill(item)
        self.after(80, self._focus_title)

    def _center(self, parent, width, height):
        parent.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - width) // 2, 0)
        y = parent.winfo_rooty() + max((parent.winfo_height() - height) // 2, 0)
        self.geometry(f"{width}x{height}+{x}+{max(y, 20)}")

    def _focus_title(self):
        try:
            self.lift()
            self.title_entry.focus_set()
        except tk.TclError:
            pass

    def _build(self):
        tk.Label(self, text="编辑任务" if self.item else "添加任务", bg=THEME["bg"], fg=THEME["text"], font=("Microsoft YaHei UI", 18, "bold")).pack(anchor="w", padx=28, pady=(24, 4))
        tk.Label(self, text="完善任务细节。", bg=THEME["bg"], fg=THEME["sub"], font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=28, pady=(0, 14))

        buttons = tk.Frame(self, bg=THEME["bg"])
        buttons.pack(side="bottom", fill="x", padx=24, pady=(0, 22))
        tk.Button(buttons, text="取消", command=self.destroy, bg=THEME["soft"], fg=THEME["text"], bd=0, padx=28, pady=10).pack(side="left")
        tk.Button(buttons, text="确定", command=self.save, bg=THEME["primary"], fg="white", bd=0, padx=34, pady=10).pack(side="right")

        form = tk.Frame(self, bg=THEME["surface"], highlightthickness=1, highlightbackground=THEME["border"], height=440)
        form.pack(fill="both", expand=True, padx=24, pady=(0, 12))
        form.pack_propagate(False)

        self._label(form, "标题 *").pack(fill="x", padx=18, pady=(18, 6))
        self.title_entry = tk.Entry(form, font=("Microsoft YaHei UI", 11), relief="solid", bd=1)
        self.title_entry.pack(fill="x", padx=18, ipady=8, pady=(0, 14))

        row = tk.Frame(form, bg=THEME["surface"])
        row.pack(fill="x", padx=18, pady=(0, 14))
        left = tk.Frame(row, bg=THEME["surface"])
        left.pack(side="left", fill="x", expand=True, padx=(0, 8))
        right = tk.Frame(row, bg=THEME["surface"])
        right.pack(side="left", fill="x", expand=True, padx=(8, 0))

        self._label(left, "分类").pack(fill="x", pady=(0, 6))
        self.category_var = tk.StringVar(value=self.categories[0])
        self.category_box = ttk.Combobox(left, values=self.categories, textvariable=self.category_var, state="readonly")
        self.category_box.pack(fill="x", ipady=5)

        self._label(right, "优先级").pack(fill="x", pady=(0, 6))
        self.priority_var = tk.StringVar(value="中")
        self.priority_box = ttk.Combobox(right, values=["低", "中", "高", "紧急"], textvariable=self.priority_var, state="readonly")
        self.priority_box.pack(fill="x", ipady=5)

        self._label(form, "截止日期").pack(fill="x", padx=18, pady=(0, 6))
        date_row = tk.Frame(form, bg=THEME["surface"])
        date_row.pack(fill="x", padx=18, pady=(0, 14))
        self.due_date_var = tk.StringVar(value="")
        self.date_button = tk.Button(date_row, text="点击选择日期", command=self.open_calendar, bg=THEME["soft"], fg=THEME["text"], bd=0, anchor="w", padx=12, pady=9)
        self.date_button.pack(side="left", fill="x", expand=True, padx=(0, 8))
        tk.Button(date_row, text="清除", command=self.clear_date, bg=THEME["soft"], fg=THEME["sub"], bd=0, padx=16, pady=9).pack(side="right")

        self._label(form, "标签").pack(fill="x", padx=18, pady=(0, 6))
        self.tags_entry = tk.Entry(form, font=("Microsoft YaHei UI", 10), relief="solid", bd=1)
        self.tags_entry.pack(fill="x", padx=18, ipady=8, pady=(0, 14))

        self._label(form, "备注").pack(fill="x", padx=18, pady=(0, 6))
        self.notes_text = tk.Text(form, height=5, font=("Microsoft YaHei UI", 10), relief="solid", bd=1, wrap="word")
        self.notes_text.pack(fill="both", expand=True, padx=18, pady=(0, 18))


    def _label(self, parent, text):
        return tk.Label(parent, text=text, bg=THEME["surface"], fg=THEME["sub"], anchor="w", font=("Microsoft YaHei UI", 10, "bold"))

    def _fill(self, item):
        self.title_entry.insert(0, item.get("title", ""))
        self.category_var.set(item.get("category", "其他"))
        self.priority_var.set(item.get("priority", "中"))
        self.due_date_var.set(item.get("due_date", ""))
        self.sync_date_button()
        self.tags_entry.insert(0, ", ".join(item.get("tags", [])))
        self.notes_text.insert("1.0", item.get("notes", ""))

    def sync_date_button(self):
        self.date_button.configure(text=self.due_date_var.get() or "点击选择日期")

    def clear_date(self):
        self.due_date_var.set("")
        self.sync_date_button()

    def open_calendar(self):
        if self.calendar_popup and self.calendar_popup.winfo_exists():
            self.calendar_popup.lift()
            return
        selected = self.due_date_var.get().strip()
        if selected:
            try:
                y, m, _ = [int(p) for p in selected.split("-")]
                self.calendar_year, self.calendar_month = y, m
            except ValueError:
                pass
        self.calendar_popup = tk.Toplevel(self)
        self.calendar_popup.title("选择日期")
        self.calendar_popup.geometry(f"390x360+{self.winfo_rootx()+70}+{self.winfo_rooty()+210}")
        self.calendar_popup.resizable(False, False)
        self.calendar_popup.configure(bg=THEME["bg"])
        self.render_calendar()

    def render_calendar(self):
        for child in self.calendar_popup.winfo_children():
            child.destroy()
        head = tk.Frame(self.calendar_popup, bg=THEME["bg"])
        head.pack(fill="x", padx=22, pady=(16, 10))
        tk.Button(head, text="‹", command=lambda: self.shift_month(-1), bd=0, bg=THEME["soft"], width=5).pack(side="left")
        tk.Label(head, text=f"{self.calendar_year}年{self.calendar_month}月", bg=THEME["bg"], fg=THEME["text"], font=("Microsoft YaHei UI", 12, "bold")).pack(side="left", expand=True)
        tk.Button(head, text="›", command=lambda: self.shift_month(1), bd=0, bg=THEME["soft"], width=5).pack(side="right")
        grid = tk.Frame(self.calendar_popup, bg=THEME["bg"])
        grid.pack(fill="both", expand=True, padx=22)
        for col in range(7):
            grid.grid_columnconfigure(col, weight=1, minsize=42)
        for col, name in enumerate(["一", "二", "三", "四", "五", "六", "日"]):
            tk.Label(grid, text=name, bg=THEME["bg"], fg=THEME["sub"], width=5).grid(row=0, column=col, pady=(0, 4), sticky="nsew")
        today = date.today().strftime("%Y-%m-%d")
        selected = self.due_date_var.get().strip()
        for row, week in enumerate(calendar.monthcalendar(self.calendar_year, self.calendar_month), start=1):
            for col, day in enumerate(week):
                if day == 0:
                    tk.Label(grid, text="", bg=THEME["bg"], width=5).grid(row=row, column=col, padx=3, pady=3, sticky="nsew")
                    continue
                value = f"{self.calendar_year:04d}-{self.calendar_month:02d}-{day:02d}"
                active = value == selected
                is_today = value == today
                tk.Button(grid, text=str(day), command=lambda v=value: self.select_date(v), width=5, bd=0, bg=THEME["primary"] if active else ("#DDEBFF" if is_today else THEME["surface"]), fg="white" if active else THEME["text"]).grid(row=row, column=col, padx=3, pady=3, sticky="nsew")
        tk.Button(self.calendar_popup, text="清除日期", command=lambda: self.select_date(""), bd=0, bg=THEME["soft"], pady=8).pack(fill="x", padx=22, pady=(0, 16))

    def shift_month(self, delta):
        month = self.calendar_month + delta
        if month < 1:
            self.calendar_month = 12
            self.calendar_year -= 1
        elif month > 12:
            self.calendar_month = 1
            self.calendar_year += 1
        else:
            self.calendar_month = month
        self.render_calendar()

    def select_date(self, value):
        self.due_date_var.set(value)
        self.sync_date_button()
        if self.calendar_popup and self.calendar_popup.winfo_exists():
            self.calendar_popup.destroy()

    def parse_tags(self):
        raw = self.tags_entry.get().strip()
        if not raw:
            return []
        return [t.strip() for t in raw.replace("，", ",").split(",") if t.strip()]

    def save(self):
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showwarning("提示", "请输入任务标题", parent=self)
            return
        result = {
            "title": title,
            "category": self.category_var.get(),
            "priority": self.priority_var.get(),
            "due_date": self.due_date_var.get().strip(),
            "due_time": "",
            "reminder_time": "",
            "notes": self.notes_text.get("1.0", "end").strip(),
            "tags": self.parse_tags(),
        }
        self.destroy()
        if self.on_save:
            self.parent.after(0, lambda: self.on_save(result))


class CategoryDialog(tk.Toplevel):
    def __init__(self, parent, data, on_change=None):
        super().__init__(parent)
        self.data = data
        self.on_change = on_change
        self.title("分类管理")
        self.geometry("420x500")
        self.resizable(False, False)
        self.configure(bg=THEME["bg"])
        self._center(parent, 420, 500)
        self.build()

    def _center(self, parent, width, height):
        parent.update_idletasks()
        x = parent.winfo_rootx() + max((parent.winfo_width() - width) // 2, 0)
        y = parent.winfo_rooty() + max((parent.winfo_height() - height) // 2, 0)
        self.geometry(f"{width}x{height}+{x}+{max(y, 20)}")

    def build(self):
        tk.Label(self, text="分类管理", bg=THEME["bg"], fg=THEME["text"], font=("Microsoft YaHei UI", 17, "bold")).pack(anchor="w", padx=24, pady=(22, 4))
        tk.Label(self, text="删除分类后，相关任务会移动到“其他”。", bg=THEME["bg"], fg=THEME["sub"], font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=24, pady=(0, 12))
        self.list_frame = tk.Frame(self, bg=THEME["bg"])
        self.list_frame.pack(fill="both", expand=True, padx=22, pady=4)
        self.redraw()
        add = tk.Frame(self, bg=THEME["bg"])
        add.pack(fill="x", padx=24, pady=14)
        self.entry = tk.Entry(add, font=("Microsoft YaHei UI", 10), relief="solid", bd=1)
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        tk.Button(add, text="添加", command=self.add_category, bg=THEME["primary"], fg="white", bd=0, padx=18, pady=9).pack(side="right")
        tk.Button(self, text="完成", command=self.destroy, bg=THEME["primary"], fg="white", bd=0, padx=32, pady=9).pack(pady=(0, 18))

    def redraw(self):
        for child in self.list_frame.winfo_children():
            child.destroy()
        for cat in self.data["categories"]:
            row = tk.Frame(self.list_frame, bg=THEME["surface"], highlightthickness=1, highlightbackground=THEME["border"])
            row.pack(fill="x", pady=4)
            tk.Label(row, text=cat, bg=THEME["surface"], fg=THEME["text"], font=("Microsoft YaHei UI", 10, "bold")).pack(side="left", padx=12, pady=10)
            if len(self.data["categories"]) > 1:
                tk.Button(row, text="删除", command=lambda c=cat: self.delete_category(c), bg="#FFE8EA", fg=THEME["bad"], bd=0, padx=12, pady=6).pack(side="right", padx=8, pady=8)

    def add_category(self):
        name = self.entry.get().strip()
        if not name:
            return
        if storage.add_category(self.data, name):
            self.entry.delete(0, "end")
            self.redraw()
            if self.on_change:
                self.on_change()
        else:
            messagebox.showwarning("提示", "该分类已存在", parent=self)

    def delete_category(self, name):
        if messagebox.askyesno("确认", f"确定删除分类「{name}」吗？\n该分类下的任务将移至「其他」。", parent=self):
            storage.delete_category(self.data, name)
            self.redraw()
            if self.on_change:
                self.on_change()