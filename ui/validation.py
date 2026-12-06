# -*- coding: utf-8 -*-
"""ui/validation.py —— 输入校验（界面与算法之间的一道闸）。

三条要求：
    1. 非数字（abc、1.5、空）→ 抛 InputError，由界面弹提示，不许崩；
    2. 超出当前位宽范围（8 位 -128~127，16 位 -32768~32767）→ 抛 InputError；
    3. 校验通过后返回 (a, b, width)，交给 core.bitops.add_steps()。

注意：这里只做“能不能当输入”的判断，不判断溢出、不碰补码 ——
溢出由 add_steps() 用硬件（C_out ⊕ C_n-1）与数学两套算法互证。
"""

from __future__ import annotations

import re

# 只接受十进制整数：可选正负号 + 若干数字；拒绝 "1.5"、"1e3"、"abc"、空串
_INT_RE = re.compile(r"^[+-]?\d+$")

# 补码可表示范围（与 core/bitops.py 的 width 支持保持一致）
RANGES = {
    8: (-128, 127),
    16: (-32768, 32767),
}


class InputError(ValueError):
    """输入不合法。title/message 直接给 messagebox，field 用来标红哪个输入框。"""

    def __init__(self, title: str, message: str, field: str | None = None):
        super().__init__(message)
        self.title = title
        self.message = message
        self.field = field


def range_of(width: int) -> tuple[int, int]:
    """位宽 -> (最小值, 最大值)；位宽非法时抛 InputError。"""
    try:
        return RANGES[int(width)]
    except (KeyError, TypeError, ValueError):
        raise InputError("位宽错误",
                         f"位宽只能是 8 或 16，当前为 {width!r}。") from None


def parse_int(text: str, field: str) -> int:
    """把输入框文本转成整数；非法时抛 InputError（field 为 "a" / "b"）。"""
    raw = (text or "").strip()
    if not raw:
        raise InputError("输入为空", f"请输入 {field} 的值（十进制整数，例如 -5）。", field)
    if not _INT_RE.match(raw):
        raise InputError("输入非法",
                         f"“{raw}” 不是十进制整数，请输入形如 -5、3、127 的整数。",
                         field)
    return int(raw)


def validate_inputs(a_text: str, b_text: str, width) -> tuple[int, int, int]:
    """一次性校验 a / b / 位宽，返回 (a, b, width)；不合法抛 InputError。"""
    try:
        width_int = int(width)
    except (TypeError, ValueError):
        raise InputError("位宽错误", f"位宽只能是 8 或 16，当前为 {width!r}。") from None

    lo, hi = range_of(width_int)
    a = parse_int(a_text, "a")
    b = parse_int(b_text, "b")

    for name, value in (("a", a), ("b", b)):
        if not lo <= value <= hi:
            raise InputError(
                "超出范围",
                f"{name} = {value} 超出 {width_int} 位补码的可表示范围 {lo} ~ {hi}。",
                name,
            )
    return a, b, width_int
