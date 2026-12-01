# ui/ 目录说明（李国标负责）

这个目录放**界面层**代码：窗口、控件、布局、事件绑定。
**不要**在这里写算法，也不要画位格（位格归 `viz/`）。

## 一、你现在要产出的文件

```
ui/
├── __init__.py       # 空文件即可
├── layout.py         # 主窗口与控件（你的主要产出）
└── theme.py          # 可选：颜色、字号、间距集中管理
```

## 二、接口约定（照这个写，组长好集成）

```python
# ui/layout.py 建议结构
import tkinter as tk
from tkinter import ttk


class AppLayout:
    """只负责搭界面、暴露控件句柄，不处理业务。"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self._setup_window()     # 1250x760、标题、背景色
        self._build_inputs()     # entry_a / entry_b / width_box / buttons
        self._build_canvas()     # 暴露 self.canvas 给 viz 层画
        self._build_log()        # 暴露 self.log (tk.Text)
        self._build_controls()   # 上一步/下一步/自动播放/速度

    def _setup_window(self): ...
    def _build_inputs(self): ...
    def _build_canvas(self): ...
    def _build_log(self): ...
    def _build_controls(self): ...
```

**关键点：界面层只暴露句柄，不判断"溢出没溢出"**，那些都问 `core.bitops.add_steps()`。

## 三、DPI 字体自适应的正确写法

```python
try:
    scale = float(root.tk.call("tk", "scaling")) / 1.33   # 1.33 是 Windows 100% 的基准
    scale = max(0.8, min(2.0, scale))                    # 必须限幅，否则 150% 缩放下字体炸掉
except Exception:
    scale = 1.0

def font(size, bold=False):
    s = max(8, int(round(size * scale)))
    return ("Microsoft YaHei UI", s, "bold" if bold else "normal")
```

## 四、三个必须避开的坑

1. **`pack` 和 `grid` 不能在同一父容器混用** —— 会抛 `TclError: cannot use geometry manager pack inside ... already has slaves managed by grid`。建议全局统一用 `grid`。
2. **输入校验**：`int(entry.get())` 要包在 `try/except ValueError` 里；超出 `-128~127`（8 位）或 `-32768~32767`（16 位）要弹 `messagebox.showerror`，不能让它崩。
3. **窗口拉伸**：Canvas 用 `fill=tk.BOTH, expand=True`，并绑 `<Configure>` 触发重绘，否则拖大窗口时画面不动。

## 五、交付指标

| 项 | 验收方式 |
|---|---|
| 能起窗口 | `python main.py` 无 traceback |
| 拉伸不崩 | 拖边缘放大缩小，控件不错位、画布跟着变 |
| 输入校验 | 输入 `abc` 或 `999` 有提示且不崩 |
| 截图 3 张 | `images/main_ui.png`、`images/invalid_input.png`、`images/width16.png` |
| PR 规范 | 标题 `feat(ui): ...`，描述里贴截图 |

## 六、起步命令

```bash
git checkout main && git pull
git checkout -b feature/liguobiao-ui
# 先写 ui/__init__.py（空）和 ui/layout.py 骨架
git add ui/
git commit -m "feat(ui): 搭建主窗口三区布局骨架"
git push -u origin feature/liguobiao-ui
```
