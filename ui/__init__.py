# -*- coding: utf-8 -*-
"""界面层（李国标 / UI·交互）。

本包只负责“窗口长什么样、控件怎么摆、输入怎么收”：
    theme.py       颜色 / 字号 / DPI 缩放 / ttk 样式
    layout.py      1250×760 主窗口三区布局（顶部输入区 / 中部 Canvas / 右侧日志）
    validation.py  输入校验（非数字、越界），只返回结果或抛 InputError

算法与渲染不在这里：位运算归 core/bitops.py，位格绘制归 viz/。
"""
