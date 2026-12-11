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
from viz.anim import TapeRenderer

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
        self.renderer = TapeRenderer(self.canvas, theme=self.theme)  # 可视化岗渲染器
        self._play_after_id = None            # 自动播放的 after 句柄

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
        if hasattr(self.ui, "btn_play"):
            self.ui.btn_play.configure(command=self.toggle_play)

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
        if event.widget is self.root:
            self.pause_playback()
            self.renderer.close()
            if self._redraw_job is not None:
                try:
                    self.root.after_cancel(self._redraw_job)
                except tk.TclError:
                    pass
                self._redraw_job = None

    # ------------------------------------------------------------ 业务
    def calculate(self) -> None:
        """校验输入 -> 调 add_steps() -> 画图 + 写日志。非法输入弹提示、保持旧画面。"""
        self.pause_playback()
        self.renderer.stop()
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
        self.pause_playback()
        self.renderer.stop()
        if not self.result:
            return
        if self.step_index < len(self.result["steps"]) - 1:
            self.step_index += 1
            self.draw_steps()
            self.refresh_log()

    def prev_step(self) -> None:
        self.pause_playback()
        self.renderer.stop()
        if not self.result:
            return
        if self.step_index > 0:
            self.step_index -= 1
            self.draw_steps()
            self.refresh_log()

    def show_all(self) -> None:
        self.pause_playback()
        self.renderer.stop()
        if not self.result:
            return
        self.step_index = len(self.result["steps"]) - 1
        self.draw_steps()
        self.refresh_log()

    # ------------------------------------------------------------ 渲染
    def draw_steps(self) -> None:
        """把当前步骤交给 viz.TapeRenderer 绘制，并刷新右下角步数状态。"""
        self.canvas.delete("all")
        if not self.result:
            self.ui.set_status("")
            return
        self.renderer.draw(self.result, self.step_index)
        total = len(self.result["steps"])
        is_overflow_stage = (
            self.result["overflow"] and self.step_index >= total - 2
        )
        suffix = " · 溢出" if is_overflow_stage else ""
        self.ui.set_status(
            f"第 {self.step_index + 1} / {total} 步{suffix}",
            alert=is_overflow_stage,
        )

    # ------------------------------------------------------------ 自动播放
    def toggle_play(self) -> None:
        """自动播放 / 暂停。"""
        if self._play_after_id is not None:
            self.pause_playback()
            return
        if not self.result:
            return
        if self.step_index >= len(self.result["steps"]) - 1:
            self.step_index = 0
        if hasattr(self.ui, "btn_play"):
            self.ui.btn_play.configure(text="暂停")
        self._play_next()

    def _play_next(self) -> None:
        if not self.result or self.step_index >= len(self.result["steps"]) - 1:
            self.pause_playback()
            return
        self.step_index += 1
        self.draw_steps()
        self.refresh_log()
        speed = self.ui.speed_var.get() if hasattr(self.ui, "speed_var") else 600
        self._play_after_id = self.root.after(max(100, int(speed)), self._play_next)

    def pause_playback(self) -> None:
        if self._play_after_id is not None:
            try:
                self.root.after_cancel(self._play_after_id)
            except tk.TclError:
                pass
            self._play_after_id = None
        if hasattr(self.ui, "btn_play"):
            try:
                self.ui.btn_play.configure(text="自动播放")
            except tk.TclError:
                pass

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
