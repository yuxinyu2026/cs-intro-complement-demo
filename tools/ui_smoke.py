# -*- coding: utf-8 -*-
"""tools/ui_smoke.py —— 界面冒烟测试（提 PR 前在 Windows 实机跑一遍）。

覆盖 reviewer 关心的四件事：
    1. `python main.py` 同款窗口能否正常启动（不弹 traceback）；
    2. 拉伸窗口时 Canvas 是否跟着变大/变小；
    3. Tab 键顺序是否完整（含自动播放 / 调速），Shift+Tab 是否反向；
    4. 右侧日志只读（键盘 / 粘贴 / 剪切 / 清空都改不动）、复制是否可用；
    5. `abc` 与 `128`（超出 8 位）是否弹提示且不崩。

用法（需要图形桌面）：
    python tools/ui_smoke.py
退出码 0 = 全部通过，1 = 有失败项。
"""

from __future__ import annotations

import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import tkinter as tk
from tkinter import messagebox

import main as app_main


def run() -> int:
    failures = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
        if not ok:
            failures.append(name)

    calls = []
    original_showerror = messagebox.showerror
    messagebox.showerror = lambda title, msg, **kw: calls.append((title, msg))

    root = None
    try:
        root = tk.Tk()
        app = app_main.ComplementApp(root)
        root.update()
        root.focus_force()

        check("窗口启动", root.title().startswith("补码加减法运算模拟器"), root.title())
        check("初始尺寸 1250x760",
              (root.winfo_width(), root.winfo_height()) == (1250, 760),
              f"{root.winfo_width()}x{root.winfo_height()}")

        # ---- 拉伸
        root.geometry("1500x880")
        root.update()
        big = app.canvas.winfo_width()
        root.geometry("1000x640")
        root.update()
        small = app.canvas.winfo_width()
        root.geometry("1250x760")
        root.update()
        check("Canvas 随窗口拉伸", big > small > 0, f"{small} -> {big}")

        # ---- Tab 顺序
        order = app.ui._tab_order
        check("Tab 顺序含播放/调速",
              app.ui.btn_play in order and app.ui.speed_scale in order,
              f"{len(order)} 个控件")

        app.entry_a.focus_set()
        root.update()
        visited = [root.focus_get()]
        for _ in range(len(order)):
            current = root.focus_get()
            if current is None:
                break
            current.event_generate("<Tab>")
            root.update()
            visited.append(root.focus_get())
        check("Tab 走完一圈回到起点",
              len(set(visited)) == len(order) and visited[-1] is app.entry_a,
              f"{len(set(visited))}/{len(order)}")

        root.focus_get().event_generate("<Shift-Tab>")
        root.update()
        check("Shift+Tab 反向", root.focus_get() is order[-1], str(root.focus_get()))

        # ---- 日志只读 / 可复制
        app.log.focus_set()
        root.update()
        before = app.log.get("1.0", "end-1c")
        for keysym in ("a", "BackSpace", "Delete"):
            app.log.event_generate("<KeyPress>", keysym=keysym)
            root.update()
        root.clipboard_clear()
        root.clipboard_append("PASTED")
        for sequence in ("<<Paste>>", "<<Cut>>", "<<Clear>>"):
            app.log.event_generate(sequence)
            root.update()
        check("日志只读（键盘/粘贴/剪切/清空）",
              app.log.get("1.0", "end-1c") == before)

        def clipboard() -> str:
            try:
                return root.clipboard_get()
            except tk.TclError:
                return ""

        app.log.tag_add("sel", "1.0", "1.5")
        root.clipboard_clear()
        app.log.event_generate("<Control-c>")
        root.update()
        ctrl_c = clipboard()
        root.clipboard_clear()
        app.log.event_generate("<Control-Insert>")
        root.update()
        ctrl_insert = clipboard()
        check("日志可复制（Ctrl+C / Ctrl+Insert）",
              bool(ctrl_c) and ctrl_c == ctrl_insert,
              f"{ctrl_c!r} / {ctrl_insert!r}")

        # ---- 非法输入
        def fill(a, b, width):
            app.entry_a.delete(0, tk.END)
            app.entry_a.insert(0, str(a))
            app.entry_b.delete(0, tk.END)
            app.entry_b.insert(0, str(b))
            app.width_var.set(str(width))
            app.calculate()

        calls.clear()
        fill("abc", 3, 8)
        check("abc 弹窗拦截", bool(calls) and "输入非法" in calls[-1][0], str(calls[-1:]))
        check("abc 输入框标红",
              app.ui.error_var.get() != "" and app.entry_a.cget("style") == "Error.TEntry")

        calls.clear()
        fill(128, 3, 8)
        check("128 越界拦截", bool(calls) and "超出范围" in calls[-1][0], str(calls[-1:]))

        # ---- 16 位与溢出
        calls.clear()
        fill(-300, 258, 16)
        app.show_all()
        check("16 位模式", app.result["width"] == 16
              and app.result["result_signed"] == -42 and not calls,
              f"{app.result['result_signed']}")

        fill(100, 100, 8)
        app.show_all()
        check("8 位溢出提示", app.result["overflow"] is True)

    except Exception:                       # noqa: BLE001
        traceback.print_exc()
        failures.append("异常退出")
    finally:
        messagebox.showerror = original_showerror
        if root is not None:
            try:
                root.destroy()
            except tk.TclError:
                pass

    print("-" * 46)
    if failures:
        print(f"FAILED: {len(failures)} 项 -> {failures}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(run())
