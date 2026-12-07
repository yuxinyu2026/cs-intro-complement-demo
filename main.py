# -*- coding: utf-8 -*-
"""main.py —— 补码加减法运算模拟器（界面集成版）

分工：
    界面布局   ui/layout.py（李国标 / UI·交互）
    输入校验   ui/validation.py
    算法引擎   core/bitops.py（本文件只调用 add_steps()，不重写、不判溢出）
    本文件     把三者接起来：取输入 → 校验 → 调算法 → 画 Canvas / 写右侧日志

运行：
    python main.py
"""

from __future__ import annotations

import sys

try:                                    # tkinter 属于标准库，但某些精简版 Python 会缺失
    import tkinter as tk
    from tkinter import messagebox
except Exception:                       # noqa: BLE001
    print("当前 Python 没有 tkinter，无法启动图形界面。")
    print("可改用命令行验证核心逻辑：python core/bitops.py")
    sys.exit(1)

from core.bitops import add_steps, bits_to_str, to_twos_complement_steps
from ui import theme as theme_mod
from ui.layout import AppLayout
from ui.validation import InputError, validate_inputs

COLORS = theme_mod.COLORS


class ComplementApp:
    """主应用：布局在 ui.AppLayout，本类负责业务与 Canvas 渲染。"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.ui = AppLayout(root)
        self.theme = self.ui.theme
        self._scale = self.theme.scale        # 兼容旧字段

        # 兼容旧接口：tools/shoot.py 等脚本按这些属性名取控件
        self.entry_a = self.ui.entry_a
        self.entry_b = self.ui.entry_b
        self.width_var = self.ui.width_var
        self.width_box = self.ui.width_box
        self.canvas = self.ui.canvas
        self.log = self.ui.log
        self.status_var = self.ui.status_var

        self.result = None                    # 最近一次 add_steps() 的返回值
        self.step_index = 0                   # 当前播放到第几步
        self._redraw_job = None               # <Configure> 重绘的防抖句柄

        self._bind_events()
        self._configure_log_tags()
        self.reset()                          # 启动先算默认值 -5 + 3，界面不空白

    # ------------------------------------------------------------ 绑定
    def _bind_events(self) -> None:
        self.ui.btn_calc.configure(command=self.calculate)
        self.ui.btn_reset.configure(command=self.reset)
        self.ui.btn_prev.configure(command=self.prev_step)
        self.ui.btn_next.configure(command=self.next_step)
        self.ui.btn_all.configure(command=self.show_all)

        # 位宽下拉一改就重算（越界时走弹窗，不崩）
        self.width_box.bind("<<ComboboxSelected>>", lambda _e: self.calculate())

        # 输入框回车 = 点计算；一开始改字就把红框清掉
        for entry in (self.entry_a, self.entry_b):
            entry.bind("<Return>", lambda _e: self.calculate())
            entry.bind("<KeyRelease>", self._on_edit)

        # 窗口拉伸 -> 画布重绘（加 45ms 防抖，拖动时不会一像素重绘一次）
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.root.bind("<Destroy>", self._on_destroy, add="+")

    def _configure_log_tags(self) -> None:
        self.log.tag_configure("title", foreground=COLORS["accent"],
                               font=self.theme.font(11, bold=True),
                               spacing1=4, spacing3=2)
        self.log.tag_configure("muted", foreground=COLORS["muted"],
                               font=self.theme.font(9))
        self.log.tag_configure("mono", font=self.theme.font(10, mono=True))

    def _on_edit(self, _event=None) -> None:
        # 用户开始改输入：先撤销上一条错误提示，避免红框一直挂着
        self.ui.clear_error()

    def _on_canvas_configure(self, _event=None) -> None:
        if self._redraw_job is not None:
            try:
                self.root.after_cancel(self._redraw_job)
            except tk.TclError:
                pass
        self._redraw_job = self.root.after(45, self._redraw_after_resize)

    def _redraw_after_resize(self) -> None:
        self._redraw_job = None
        self.draw_steps()

    def _on_destroy(self, event) -> None:
        if event.widget is self.root and self._redraw_job is not None:
            try:
                self.root.after_cancel(self._redraw_job)
            except tk.TclError:
                pass
            self._redraw_job = None

    # ------------------------------------------------------------ 业务
    def calculate(self) -> None:
        """校验输入 -> 调 add_steps() -> 画图 + 写日志。非法输入弹提示、保持旧画面。"""
        try:
            a, b, width = validate_inputs(
                self.entry_a.get(), self.entry_b.get(), self.width_var.get()
            )
        except InputError as exc:
            self._show_input_error(exc)
            return

        self.ui.clear_error()
        self.result = add_steps(a, b, width)     # 算法只在这里调用，界面不重算
        self.step_index = 0
        self.draw_steps()
        self.refresh_log()

    def _show_input_error(self, exc: InputError) -> None:
        self.ui.show_error(exc.message, exc.field)
        try:
            self.root.bell()
        except tk.TclError:
            pass
        # 弹窗提示；parent 指定主窗口，关闭后还能直接改输入重试
        messagebox.showerror(exc.title, exc.message, parent=self.root)

    def reset(self) -> None:
        self.entry_a.delete(0, tk.END)
        self.entry_a.insert(0, "-5")
        self.entry_b.delete(0, tk.END)
        self.entry_b.insert(0, "3")
        self.width_var.set("8")
        self.ui.clear_error()
        self.calculate()

    def next_step(self) -> None:
        if not self.result:
            return
        if self.step_index < len(self.result["steps"]) - 1:
            self.step_index += 1
            self.draw_steps()
            self.refresh_log()

    def prev_step(self) -> None:
        if not self.result:
            return
        if self.step_index > 0:
            self.step_index -= 1
            self.draw_steps()
            self.refresh_log()

    def show_all(self) -> None:
        if not self.result:
            return
        self.step_index = len(self.result["steps"]) - 1
        self.draw_steps()
        self.refresh_log()

    # ------------------------------------------------------------ 渲染
    def draw_steps(self) -> None:
        """把当前步骤的三行位格画到 Canvas：a / b / 和，带高亮与进位标记。"""
        c = self.canvas
        c.delete("all")
        if not self.result:
            return

        step = self.result["steps"][self.step_index]
        width = self.result["width"]
        total_steps = len(self.result["steps"])

        # 画布尺寸每次重绘都重新取 -> 窗口拉大拉小，位格跟着重新排布
        cw = max(c.winfo_width(), 520)
        ch = max(c.winfo_height(), 300)

        cell = min(56, int((cw - 140) / max(width, 8)))
        cell = max(cell, 26)
        gap = 2
        total_w = width * (cell + gap)
        x0 = max(10, (cw - total_w) // 2)
        row_y = [ch * 0.17, ch * 0.39, ch * 0.64]

        labels = [
            ("a", step["a_bits"]),
            ("b", step["b_bits"]),
            ("和", step["sum_bits"]),
        ]
        highlight = step.get("highlight")

        for row, (name, bits) in enumerate(labels):
            y = row_y[row]
            c.create_text(x0 - 24, y + cell / 2, text=name,
                          font=self.theme.font(12, bold=True),
                          fill=COLORS["muted"])
            for i in range(width):
                x = x0 + i * (cell + gap)
                bit = bits[i] if bits and i < len(bits) else None

                if bit is None:
                    fill = COLORS["cell_empty"]
                else:
                    fill = COLORS["card"]
                if row == 2 and highlight is not None and i == highlight:
                    fill = COLORS["cell_hi"]
                outline = COLORS["accent"] if (row == 2 and bit is not None) else "#D5DBE3"

                c.create_rectangle(x, y, x + cell, y + cell,
                                   fill=fill, outline=outline, width=2)
                c.create_text(x + cell / 2, y + cell / 2,
                              text="" if bit is None else str(bit),
                              font=self.theme.font(int(cell * 0.42), bold=True, mono=True),
                              fill=COLORS["text"])

        # 进位链：画在 b 行与“和”行之间；↑ 表示有进位，· 表示没有
        carries = step.get("carry_bits")
        if carries:
            y_arrow = row_y[1] + cell + 20
            for i in range(width - 1):
                cin = carries[width - 1 - (i + 1)] if i + 1 < len(carries) else 0
                x = x0 + (i + 1) * (cell + gap)
                color = COLORS["accent"] if cin else "#C9D1DA"
                c.create_text(x - gap / 2, y_arrow,
                              text="↑" if cin else "·",
                              font=self.theme.font(10, mono=True),
                              fill=color)

        # 底部结果行：未溢出绿色给结果，溢出红色提示“结果不可信”
        is_last = self.step_index >= total_steps - 1
        if is_last:
            if self.result["overflow"]:
                text = f"溢出！{self.result['overflow_reason']}  →  结果不可信"
                color = COLORS["overflow"]
            else:
                text = (f"结果 = {self.result['result_signed']}"
                        f"（补码 {bits_to_str(self.result['sum_bits'])}）")
                color = COLORS["ok"]
            c.create_text(cw / 2, ch * 0.90, text=text,
                          font=self.theme.font(14, bold=True), fill=color)

        self.ui.set_status(f"第 {self.step_index + 1}/{total_steps} 步 · {width} 位",
                           alert=bool(is_last and self.result["overflow"]))

    def refresh_log(self) -> None:
        """右侧步骤日志：当前步骤说明 + 负数的求补全过程。"""
        if not self.result:
            return

        r = self.result
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END,
                        f"a = {r['a']}    b = {r['b']}    位宽 {r['width']} 位\n",
                        "muted")
        self.log.insert(tk.END, "─" * 22 + "\n", "muted")

        step = r["steps"][self.step_index]
        self.log.insert(tk.END, f"{step['title']}\n", "title")
        self.log.insert(tk.END, f"{step['note']}\n")

        # 负数求补也顺带展示，帮助理解（数据来自 core，不在这里重算）
        if self.step_index >= 1:
            for value in (r["a"], r["b"]):
                if value < 0:
                    self.log.insert(tk.END, f"\n{value} 的求补过程\n", "title")
                    for s in to_twos_complement_steps(value, r["width"]):
                        self.log.insert(tk.END, f"{s['title']}  ", "muted")
                        self.log.insert(tk.END, f"{bits_to_str(s['bits'])}\n", "mono")
                        self.log.insert(tk.END, f"  {s['note']}\n")

        self.log.see("1.0")     # 每次刷新回到顶部，先看标题再看过程


def main() -> None:
    root = tk.Tk()
    ComplementApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
