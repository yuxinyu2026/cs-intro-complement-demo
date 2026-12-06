# -*- coding: utf-8 -*-
"""ui/theme.py —— 颜色、字体、DPI 缩放与 ttk 样式集中管理。

为什么单独一层：
    * 界面层到处写 ``("Microsoft YaHei UI", 11)`` 很容易漏改，统一走 Theme.font()；
    * DPI 换算只做一次：``tk scaling`` 是“每磅多少像素”，Windows 100% 下约 1.33，
      除以 1.33 得到倍率，再限幅到 [0.8, 2.0]，避免 150% 缩放下字号炸掉。

对外：
    COLORS                 调色板（浅灰底 #F5F7FA，与文档约定一致）
    Theme(root).font(...)  取字体元组
    Theme(root).apply()    写 ttk 样式
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

# ---------------------------------------------------------------- 调色板

COLORS = {
    "bg": "#F5F7FA",          # 窗口底色（浅灰）
    "card": "#FFFFFF",        # 画布 / 日志卡片
    "text": "#1F2933",        # 主文字
    "muted": "#6B7785",       # 次要文字
    "accent": "#2F6FED",      # 主色（计算按钮、位格边框）
    "accent_dark": "#1F55C0",
    "overflow": "#D93025",    # 溢出 / 错误提示
    "ok": "#188038",          # 正常结果
    "border": "#E3E8EF",      # 卡片描边
    "log_bg": "#FBFCFE",      # 日志底色
    "error_bg": "#FFF3F2",    # 非法输入时的输入框底色
    "cell_empty": "#F0F2F5",  # 尚未算出的位格
    "cell_hi": "#FFE9A8",     # 当前相加位的黄色高亮
}

CHINESE_FONT = "Microsoft YaHei UI"   # 中文必须用它，默认字体在 Windows 上会糊
MONO_FONT = "Consolas"                # 0/1 位串用等宽，位数对齐


def compute_scale(root: tk.Misc) -> float:
    """按系统 DPI 算缩放倍率，并限幅到 [0.8, 2.0]。"""
    try:
        raw = float(root.tk.call("tk", "scaling")) / 1.33
    except (tk.TclError, ValueError, TypeError):
        return 1.0
    return max(0.8, min(2.0, raw))


class Theme:
    """一个窗口一份主题；先建 Theme，再建控件。"""

    def __init__(self, root: tk.Misc):
        self.root = root
        self.scale = compute_scale(root)
        self.style = ttk.Style(root)
        try:
            self.style.theme_use("clam")     # clam 对跨平台配色支持最好
        except tk.TclError:
            pass
        self.apply()

    # ------------------------------------------------------------ 字体
    def font(self, size: int, bold: bool = False, mono: bool = False):
        """返回 tk 字体元组：字号按 DPI 缩放，最小 8。"""
        px = max(8, int(round(size * self.scale)))
        family = MONO_FONT if mono else CHINESE_FONT
        if bold:
            return (family, px, "bold")
        return (family, px)

    # ------------------------------------------------------------ 样式
    def apply(self) -> None:
        s = self.style

        # 容器 / 文字
        s.configure("TFrame", background=COLORS["bg"])
        s.configure("Header.TFrame", background=COLORS["bg"])
        s.configure("TLabel", background=COLORS["bg"],
                    foreground=COLORS["text"], font=self.font(11))
        s.configure("Title.TLabel", background=COLORS["bg"],
                    foreground=COLORS["text"], font=self.font(17, bold=True))
        s.configure("Hint.TLabel", background=COLORS["bg"],
                    foreground=COLORS["muted"], font=self.font(9))
        s.configure("Error.TLabel", background=COLORS["bg"],
                    foreground=COLORS["overflow"], font=self.font(10))
        s.configure("Status.TLabel", background=COLORS["bg"],
                    foreground=COLORS["muted"], font=self.font(11, bold=True))
        s.configure("Alert.TLabel", background=COLORS["bg"],
                    foreground=COLORS["overflow"], font=self.font(11, bold=True))

        # 按钮：普通按钮走 clam 默认，计算按钮用主色实心
        s.configure("TButton", font=self.font(11), padding=(12, 6))
        s.map("TButton",
              background=[("active", "#E8EEF9"), ("pressed", "#DCE5F6")])
        s.configure("Accent.TButton", font=self.font(11, bold=True),
                    padding=(14, 6), background=COLORS["accent"],
                    foreground="#FFFFFF", borderwidth=0)
        s.map("Accent.TButton",
              background=[("disabled", "#A9C0EE"),
                          ("pressed", COLORS["accent_dark"]),
                          ("active", COLORS["accent_dark"])],
              foreground=[("disabled", "#F3F6FC")])

        # 输入框 / 下拉框
        s.configure("TEntry", fieldbackground=COLORS["card"],
                    foreground=COLORS["text"], padding=(6, 4))
        s.map("TEntry", bordercolor=[("focus", COLORS["accent"])])
        s.configure("Error.TEntry", fieldbackground=COLORS["error_bg"],
                    foreground=COLORS["text"], padding=(6, 4),
                    bordercolor=COLORS["overflow"],
                    lightcolor=COLORS["overflow"], darkcolor=COLORS["overflow"])
        s.configure("TCombobox", padding=(4, 3),
                    fieldbackground=COLORS["card"],
                    foreground=COLORS["text"])
        s.map("TCombobox",
              fieldbackground=[("readonly", COLORS["card"])],
              bordercolor=[("focus", COLORS["accent"])])

        # 滚动条
        s.configure("TScrollbar", background="#C9D1DA",
                    troughcolor=COLORS["log_bg"], borderwidth=0, arrowsize=12)

        # 下拉列表（Tk 原生 Listbox，不归 ttk 管，只能走 option 数据库）
        self.root.option_add("*TCombobox*Listbox.font", self.font(11))
        self.root.option_add("*TCombobox*Listbox.background", COLORS["card"])
        self.root.option_add("*TCombobox*Listbox.foreground", COLORS["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", COLORS["accent"])
