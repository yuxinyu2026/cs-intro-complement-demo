# -*- coding: utf-8 -*-
"""viz/anim.py —— 位格渲染、位权标注、进位链与溢出闪烁（可视化 / 动画层）。

设计约定：
    1. 只消费 core.bitops.add_steps() 返回的 state 字典，不在渲染层重算任何位运算。
    2. 每次绘制前先 canvas.delete("all")，避免残影；屏幕外图元自动剔除。
    3. 所有 after() 定时器都通过 stop() / close() 统一取消，切步或关窗不报 TclError。
"""

from __future__ import annotations

import tkinter as tk


class TapeRenderer:
    """在 Tk Canvas 上渲染补码加法的三行位格、位权、进位链和溢出提示。"""

    COLORS = {
        "ink": "#243247",
        "muted": "#6B7785",
        "cell": "#FFFFFF",
        "cell_empty": "#F0F2F5",
        "edge": "#D5DBE3",
        "blue": "#2F6FED",
        "highlight": "#FFE9A8",
        "zero": "#C9D1DA",
        "red": "#D93025",
        "red_soft": "#FCE8E6",
        "green": "#188038",
        "green_soft": "#E6F4EA",
    }

    def __init__(self, canvas: tk.Canvas, theme=None):
        self.canvas = canvas
        self.theme = theme
        self._after_id: str | None = None
        self._result: dict | None = None
        self._index: int = 0
        self._flash_count: int = 0
        self._flash_on: bool = False

    def _font(self, size: int, bold: bool = False, mono: bool = False):
        if self.theme is not None:
            return self.theme.font(size, bold=bold, mono=mono)
        family = "Consolas" if mono else "Microsoft YaHei UI"
        return (family, size, "bold") if bold else (family, size)

    def _weight_label(self, width: int, idx: int) -> str:
        """返回第 idx 位（高位在前）的补码位权标注。"""
        power = width - 1 - idx
        if width == 8:
            val = -(1 << power) if idx == 0 else (1 << power)
            return str(val)
        return f"-2^{power}" if idx == 0 else f"2^{power}"

    def draw(self, result: dict, step_index: int) -> None:
        """把第 step_index 步的快照画到画布上。"""
        is_new_state = (self._result is not result or self._index != step_index)
        if is_new_state:
            self.stop()
            self._flash_count = 0
            self._flash_on = False
            self._result = result
            self._index = step_index

        c = self.canvas
        c.delete("all")

        step = result["steps"][step_index]
        width = result["width"]
        cw = max(1, c.winfo_width())
        ch = max(1, c.winfo_height())

        gap = 5 if width == 8 else 4
        cell = min(56, max(20, int((cw - 110 - gap * (width - 1)) / width)))
        total_w = width * cell + (width - 1) * gap
        x0 = max(52, (cw - total_w) / 2)

        # 垂直排版：标题 -> 位权 -> a 行 -> 进位链 -> b 行 -> 和行 -> 结果提示 -> 步骤说明
        y_title = max(24, ch * 0.08)
        row_gap = max(24, int(cell * 0.56))
        block_h = cell * 3 + row_gap * 2
        y_a = max(y_title + 48, (ch - block_h) * 0.42)
        y_b = y_a + cell + row_gap
        y_sum = y_b + cell + max(18, int(cell * 0.38))
        ys = (y_a, y_b, y_sum)

        # 顶部步骤标题
        c.create_text(
            cw / 2, y_title,
            text=step["title"],
            fill=self.COLORS["ink"],
            font=self._font(14, bold=True),
        )

        # 位权标注（位于 a 行上方，符号位用主色标红/强调）
        weight_font = self._font(8 if width == 16 else 9, mono=True)
        for i in range(width):
            x1 = x0 + i * (cell + gap)
            x2 = x1 + cell
            if x2 <= 0 or x1 >= cw:
                continue
            w_color = self.COLORS["red"] if i == 0 else self.COLORS["muted"]
            c.create_text(
                (x1 + x2) / 2, y_a - 14,
                text=self._weight_label(width, i),
                fill=w_color,
                font=weight_font,
            )

        # 三行位格：a / b / 和
        rows = (
            ("a", step["a_bits"]),
            ("b", step["b_bits"]),
            ("和", step["sum_bits"]),
        )
        label_x = max(22, x0 - 28)
        bit_font_size = max(10, int(cell * 0.36))
        bit_font = ("Consolas", bit_font_size, "bold")

        for row_idx, (label, bits) in enumerate(rows):
            y = ys[row_idx]
            c.create_text(
                label_x, y + cell / 2,
                text=label,
                fill=self.COLORS["ink"],
                font=self._font(12, bold=True),
            )
            if bits is None:
                continue
            for i, bit in enumerate(bits):
                x1 = x0 + i * (cell + gap)
                x2 = x1 + cell
                if x2 <= 0 or x1 >= cw:
                    continue
                if i == step.get("highlight"):
                    fill = self.COLORS["highlight"]
                elif bit is None:
                    fill = self.COLORS["cell_empty"]
                else:
                    fill = self.COLORS["cell"]
                outline = self.COLORS["blue"] if row_idx == 2 else self.COLORS["edge"]
                outline_w = 2 if row_idx == 2 else 1
                c.create_rectangle(
                    x1, y, x2, y + cell,
                    fill=fill, outline=outline, width=outline_w,
                )
                c.create_text(
                    (x1 + x2) / 2, y + cell / 2,
                    text="·" if bit is None else str(bit),
                    fill=self.COLORS["muted"] if bit is None else self.COLORS["ink"],
                    font=bit_font,
                )

        # 进位链（位于 a 与 b 之间，按步渐进显示）
        carries = step.get("carry_bits")
        if carries is not None:
            y_carry = y_a + cell + row_gap / 2
            for i, carry in enumerate(carries):
                bit_col = width - 1 - i
                if bit_col < 0:
                    continue
                x = x0 + bit_col * (cell + gap) + cell / 2
                if x < 0 or x > cw:
                    continue
                if carry:
                    c.create_line(
                        x, y_carry + 8, x, y_carry - 4,
                        fill=self.COLORS["blue"], width=2, arrow=tk.LAST,
                    )
                    c.create_text(
                        x, y_carry - 11,
                        text="1",
                        fill=self.COLORS["blue"],
                        font=("Consolas", 9, "bold"),
                    )
                else:
                    c.create_oval(
                        x - 2, y_carry - 2, x + 2, y_carry + 2,
                        fill=self.COLORS["zero"], outline=self.COLORS["zero"],
                    )

        # 末步结果提示（含溢出闪烁）
        if step_index == len(result["steps"]) - 1:
            self._draw_result(result, cw, ch, y_sum + cell)

        # 底部当前步骤说明
        c.create_text(
            cw / 2, ch - 26,
            text=step["note"],
            fill=self.COLORS["muted"],
            font=self._font(10),
            width=max(120, cw - 48),
        )

    def _draw_result(self, result: dict, cw: int, ch: int, y_below_sum: float) -> None:
        c = self.canvas
        ov = result["overflow"]
        y_res = min(ch - 68, max(y_below_sum + 42, ch * 0.80))

        if ov:
            text = f"溢出！{result['overflow_reason']}，结果不可信"
            # 闪烁时在“红底白字”与“浅红底红字”之间切换，既醒目又不影响任何一帧可读性
            if self._flash_on:
                bg_fill, fg_fill = self.COLORS["red"], "#FFFFFF"
            else:
                bg_fill, fg_fill = self.COLORS["red_soft"], self.COLORS["red"]

            tid = c.create_text(
                cw / 2, y_res,
                text=text,
                fill=fg_fill,
                font=self._font(14, bold=True),
            )
            bbox = c.bbox(tid)
            if bbox:
                pad_x, pad_y = 16, 7
                rect = c.create_rectangle(
                    bbox[0] - pad_x, bbox[1] - pad_y,
                    bbox[2] + pad_x, bbox[3] + pad_y,
                    fill=bg_fill, outline=self.COLORS["red"], width=2,
                )
                c.tag_lower(rect, tid)

            if self._flash_count < 6:
                self._flash_on = not self._flash_on
                self._flash_count += 1
                self._after_id = c.after(200, self._tick_flash)
            else:
                self._after_id = None
        else:
            text = f"结果 = {result['result_signed']}（未溢出，{result['overflow_reason']}）"
            c.create_text(
                cw / 2, y_res,
                text=text,
                fill=self.COLORS["green"],
                font=self._font(14, bold=True),
            )

    def _tick_flash(self) -> None:
        self._after_id = None
        if self._result is not None and self._index == len(self._result["steps"]) - 1:
            self.draw(self._result, self._index)

    def stop(self) -> None:
        """取消挂起的闪烁定时器，防止切步或关闭窗口时报 TclError。"""
        if self._after_id is not None:
            try:
                self.canvas.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    pause = stop

    def close(self) -> None:
        self.stop()
