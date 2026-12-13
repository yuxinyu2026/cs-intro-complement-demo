# -*- coding: utf-8 -*-
"""ui/layout.py —— 主窗口三区布局（李国标 / UI·交互）。

窗口结构（1250×760，可拉伸）::

    ┌──────────────────────────────────────────────────────────────┐
    │ 顶部输入区：标题 · a / b 输入框 · 位宽下拉 · 计算 / 重置       │
    │             （第二行留给非法输入的红色提示，始终占位不跳动）     │
    ├───────────────────────────────────────┬──────────────────────┤
    │                                       │                      │
    │  中部：Canvas 位格演示（随窗口拉伸）    │  右侧：步骤日志       │
    │                                       │  （可滚动 / 可复制）  │
    │                                       │                      │
    ├───────────────────────────────────────┴──────────────────────┤
    │ 底部控制条：上一步 / 下一步 / 全部展开        第 x / N 步      │
    └──────────────────────────────────────────────────────────────┘

本类只做两件事：搭界面、暴露控件句柄。业务逻辑（校验、算、画）在 main.py，
算法在 core/bitops.py。界面层不判断溢出。

三个坑的处理：
    * 同一个父容器内**只用 grid**，全文件没有一处 pack（混用会 TclError）；
    * 输入框错误态用 ttk 样式 ``Error.TEntry`` 标红，不销毁控件；
    * Canvas 放在 ``rowconfigure/columnconfigure weight=1`` 的容器里并 sticky="nsew"，
      main.py 再绑 ``<Configure>`` 重绘，窗口拉伸时画面跟着变。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import theme as theme_mod
from .validation import InputError, range_of


class AppLayout:
    """主窗口布局。属性名即“句柄”，main.py 直接拿。"""

    def __init__(self, root: tk.Tk, theme: theme_mod.Theme | None = None):
        self.root = root
        self.theme = theme or theme_mod.Theme(root)
        self.colors = theme_mod.COLORS
        self.scale = self.theme.scale

        self._setup_window()
        self._build_header()
        self._build_body()
        self._build_footer()
        self._wire_tab_order()

    # ------------------------------------------------------------ 窗口
    def _setup_window(self) -> None:
        root = self.root
        root.title("补码加减法运算模拟器 v1.0")
        root.configure(bg=self.colors["bg"])
        root.minsize(1000, 640)          # 防止拖太小把控件挤没
        root.geometry("1250x760")
        root.rowconfigure(1, weight=1)   # 只有中部（画布 + 日志）吃剩余高度
        root.columnconfigure(0, weight=1)

        # 放到屏幕中间，演示 / 截图时更整齐
        root.update_idletasks()
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x = max(0, (sw - 1250) // 2)
        y = max(0, (sh - 760) // 2 - 30)
        root.geometry(f"1250x760+{x}+{y}")

    # ------------------------------------------------------------ 顶部输入区
    def _build_header(self) -> None:
        c = self.colors
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(18, 14, 18, 2))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(9, weight=1)      # 第 9 列是弹簧，把范围提示推到最右

        title = ttk.Label(header, text="补码加减法运算模拟器", style="Title.TLabel")
        title.grid(row=0, column=0, sticky="w", padx=(0, 22))

        ttk.Label(header, text="a =").grid(row=0, column=1, padx=(0, 4))
        self.entry_a = ttk.Entry(header, width=8, justify="right",
                                 font=self.theme.font(12))
        self.entry_a.grid(row=0, column=2, padx=(0, 14))

        ttk.Label(header, text="b =").grid(row=0, column=3, padx=(0, 4))
        self.entry_b = ttk.Entry(header, width=8, justify="right",
                                 font=self.theme.font(12))
        self.entry_b.grid(row=0, column=4, padx=(0, 14))

        ttk.Label(header, text="位宽").grid(row=0, column=5, padx=(0, 4))
        self.width_var = tk.StringVar(value="8")
        self.width_box = ttk.Combobox(header, textvariable=self.width_var,
                                      values=("8", "16"), width=4,
                                      state="readonly", font=self.theme.font(11))
        self.width_box.grid(row=0, column=6, padx=(0, 14))

        self.btn_calc = ttk.Button(header, text="计算", style="Accent.TButton")
        self.btn_calc.grid(row=0, column=7, padx=(2, 6))
        self.btn_reset = ttk.Button(header, text="重置")
        self.btn_reset.grid(row=0, column=8)

        self.hint_var = tk.StringVar()
        self.hint_label = ttk.Label(header, textvariable=self.hint_var,
                                    style="Hint.TLabel")
        self.hint_label.grid(row=0, column=10, sticky="e")

        # 第二行：非法输入提示。始终存在、内容为空时高度也不为 0，避免提示出现时整页跳动
        self.error_var = tk.StringVar(value="")
        self.error_label = ttk.Label(header, textvariable=self.error_var,
                                     style="Error.TLabel", anchor="w")
        self.error_label.grid(row=1, column=1, columnspan=10,
                              sticky="ew", pady=(6, 0))

        # 位宽变化时只刷新“范围提示”，是否重算由 main.py 决定
        self.width_var.trace_add("write", lambda *_args: self.refresh_hint())
        self.refresh_hint()

    def refresh_hint(self) -> None:
        """把当前位宽的可表示范围写到右上角，例如“8 位补码：-128 ~ 127”。"""
        try:
            width = int(self.width_var.get())
            lo, hi = range_of(width)
        except (InputError, ValueError, TypeError):
            self.hint_var.set("")
            return
        self.hint_var.set(f"{width} 位补码：{lo} ~ {hi}")

    # ------------------------------------------------------------ 中部画布 + 右侧日志
    def _build_body(self) -> None:
        c = self.colors
        body = ttk.Frame(self.root, style="TFrame")
        body.grid(row=1, column=0, sticky="nsew", padx=18, pady=(8, 4))
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)                  # 画布卡片吃横向剩余空间
        body.columnconfigure(1, weight=0, minsize=368)     # 右侧日志固定宽度

        # ---- 左：Canvas 卡片
        canvas_card = tk.Frame(body, bg=c["card"],
                               highlightbackground=c["border"], highlightthickness=1)
        canvas_card.grid(row=0, column=0, sticky="nsew")
        canvas_card.rowconfigure(1, weight=1)
        canvas_card.columnconfigure(0, weight=1)
        canvas_card.columnconfigure(1, weight=0)

        tk.Label(canvas_card, text="位格演示（a / b / 和）", bg=c["card"],
                 fg=c["text"], font=self.theme.font(11, bold=True),
                 anchor="w").grid(row=0, column=0, sticky="ew",
                                  padx=14, pady=(10, 6))
        tk.Label(canvas_card, text="↑ 有进位   · 无进位", bg=c["card"],
                 fg=c["muted"], font=self.theme.font(9),
                 anchor="e").grid(row=0, column=1, sticky="e",
                                  padx=14, pady=(10, 6))

        self.canvas = tk.Canvas(canvas_card, bg=c["card"],
                                highlightthickness=0, bd=0)
        self.canvas.grid(row=1, column=0, columnspan=2, sticky="nsew",
                         padx=10, pady=(0, 10))

        # ---- 右：步骤日志卡片
        log_card = tk.Frame(body, bg=c["card"],
                            highlightbackground=c["border"], highlightthickness=1)
        log_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        log_card.rowconfigure(1, weight=1)
        log_card.columnconfigure(0, weight=1)
        log_card.columnconfigure(1, weight=0)

        tk.Label(log_card, text="步骤日志（可滚动 · 可复制）", bg=c["card"],
                 fg=c["text"], font=self.theme.font(11, bold=True),
                 anchor="w").grid(row=0, column=0, columnspan=2, sticky="w",
                                  padx=(14, 0), pady=(10, 6))

        self.log = tk.Text(log_card, width=30, height=10, wrap="word",
                           bg=c["log_bg"], fg=c["text"],
                           insertbackground=c["text"], relief="flat", bd=0,
                           font=self.theme.font(10), padx=12, pady=8,
                           spacing1=2, spacing3=4, highlightthickness=0,
                           takefocus=True)
        self.log.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
        self.log_scroll = ttk.Scrollbar(log_card, orient="vertical",
                                        command=self.log.yview)
        self.log_scroll.grid(row=1, column=1, sticky="ns", padx=(0, 6), pady=(0, 8))
        self.log.configure(yscrollcommand=self.log_scroll.set)

        # 日志只读：<Key> 拦键盘写入；<<Paste>> / <<Cut>> / <<Clear>> 与 X11 中键
        # 不经过普通按键，单独堵死，保证课堂演示时怎么误触都改不乱日志。
        self.log.bind("<Key>", self._readonly_log_key)
        for sequence in ("<<Paste>>", "<<Cut>>", "<<Clear>>", "<Button-2>"):
            self.log.bind(sequence, self._block_log_write)

    @staticmethod
    def _readonly_log_key(event: tk.Event) -> str | None:
        """日志区保持可选中复制，但拦截改写按键，避免演示时误触改乱文字。

        放行：Ctrl+C / Ctrl+A / Ctrl+Insert（复制、全选）与方向键、翻页键；
        其余按键一律 break，粘贴、删除、输入都进不来。
        """
        if event.state & 0x4 and event.keysym.lower() in ("c", "a", "insert"):
            return None
        if event.keysym in (
            "Left", "Right", "Up", "Down", "Home", "End",
            "Prior", "Next", "Shift_L", "Shift_R", "Control_L", "Control_R",
        ):
            return None
        return "break"

    @staticmethod
    def _block_log_write(_event=None) -> str:
        """拦截虚拟的粘贴 / 剪切 / 清空事件。"""
        return "break"

    # ------------------------------------------------------------ 底部控制条
    def _build_footer(self) -> None:
        footer = ttk.Frame(self.root, style="TFrame", padding=(18, 2, 18, 12))
        footer.grid(row=2, column=0, sticky="ew")
        footer.columnconfigure(6, weight=1)     # 弹簧：步数贴在右侧

        self.btn_prev = ttk.Button(footer, text="上一步")
        self.btn_prev.grid(row=0, column=0)
        self.btn_next = ttk.Button(footer, text="下一步")
        self.btn_next.grid(row=0, column=1, padx=(8, 0))
        self.btn_all = ttk.Button(footer, text="全部展开")
        self.btn_all.grid(row=0, column=2, padx=(8, 0))

        # 自动播放 + 调速（可视化岗 viz/anim.py 的播放能力）
        self.btn_play = ttk.Button(footer, text="自动播放")
        self.btn_play.grid(row=0, column=3, padx=(12, 0))
        ttk.Label(footer, text="速度", style="TLabel").grid(row=0, column=4, padx=(12, 4))
        self.speed_var = tk.IntVar(value=600)
        self.speed_scale = ttk.Scale(footer, from_=1200, to=150, variable=self.speed_var,
                                     length=120, command=lambda _v: None)
        self.speed_scale.grid(row=0, column=5, padx=(0, 4))

        self.status_var = tk.StringVar(value="")
        self.status_label = ttk.Label(footer, textvariable=self.status_var,
                                      style="Status.TLabel")
        self.status_label.grid(row=0, column=7, sticky="e")

    # ------------------------------------------------------------ 焦点顺序
    def _wire_tab_order(self) -> None:
        """显式规定 Tab 顺序：输入 → 位宽 → 计算 / 重置 → 日志 → 步进 → 播放。

        日志是 tk.Text，默认 Tab 会插入制表符；这里把 Tab 变成“下一个控件”，
        既保证键盘可达，也避免把日志内容改乱。

        自动播放 / 调速是可视化岗后加的控件，用 getattr 探测后追加：
        即使以后 viz 移除这两个控件，Tab 顺序也不会因 AttributeError 崩掉。
        """
        self._tab_order = [
            self.entry_a, self.entry_b, self.width_box,
            self.btn_calc, self.btn_reset,
            self.log,
            self.btn_prev, self.btn_next, self.btn_all,
        ]
        for name in ("btn_play", "speed_scale"):
            widget = getattr(self, name, None)
            if widget is not None:
                self._tab_order.append(widget)

        for index, widget in enumerate(self._tab_order):
            widget.bind("<Tab>", lambda _e, i=index: self._focus_at(i + 1))
            widget.bind("<Shift-Tab>", lambda _e, i=index: self._focus_at(i - 1))
            # <ISO_Left_Tab> 是 X11 的键名，Windows 下部分 Tk 版本不认识；
            # 仅在支持的平台绑定，避免整个窗口起不来。
            try:
                widget.bind("<ISO_Left_Tab>", lambda _e, i=index: self._focus_at(i - 1))
            except tk.TclError:
                pass

    def _focus_at(self, index: int) -> str:
        widget = self._tab_order[index % len(self._tab_order)]
        widget.focus_set()
        return "break"

    # ------------------------------------------------------------ 状态 / 错误
    def show_error(self, message: str, field: str | None = None) -> None:
        """显示红字提示，并把出错的输入框标红（field 为 "a" / "b"）。"""
        self.error_var.set(message)
        if field == "a":
            self.entry_a.configure(style="Error.TEntry")
        elif field == "b":
            self.entry_b.configure(style="Error.TEntry")

    def clear_error(self) -> None:
        if self.error_var.get():
            self.error_var.set("")
        self.entry_a.configure(style="TEntry")
        self.entry_b.configure(style="TEntry")

    def set_status(self, text: str, alert: bool = False) -> None:
        """底部右侧的“第 x / N 步”；溢出时用红色。"""
        self.status_var.set(text)
        self.status_label.configure(style="Alert.TLabel" if alert else "Status.TLabel")
