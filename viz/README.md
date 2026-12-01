# viz/ 目录说明（谢浩雷负责）

这个目录放**渲染层**：把 `core.bitops.add_steps()` 返回的 state 画成画面。
**不要**在这里写算法，也不要管窗口布局（布局归 `ui/`）。

## 一、你要产出的文件

```
viz/
├── __init__.py     # 空文件即可
├── anim.py         # 位格绘制 + 进位链 + 单步/自动播放（主要产出）
└── palette.py      # 可选：颜色常量集中管理
```

## 二、你唯一的数据来源

`core/bitops.py` 的 `add_steps(a, b, width)` 返回的 dict：

```python
{
    "width": 8,
    "a_bits": [1,1,1,1,1,0,1,1],        # 高位在前
    "b_bits": [0,0,0,0,0,0,1,1],
    "sum_bits": [1,1,1,1,1,1,1,0],
    "carry_bits": [0,1,1,0,0,0,0,0,0],  # 长度 width+1，[0] 恒为 0
    "carry_in_each": [0,1,1,0,0,0,0,0], # 每位进位输入（低位在前），画箭头用这个
    "overflow": False,
    "overflow_reason": "C_out(0) ⊕ C_n-1(0) = 0",
    "result_signed": -2,
    "steps": [ {title, note, a_bits, b_bits, sum_bits, carry_bits, highlight}, ... ]
}
```

**只读它，不要自己再算一遍。** 渲染层重算 = 和引擎不一致 = 演示时当场翻车。

## 三、渲染函数建议签名

```python
# viz/anim.py
class TapeRenderer:
    def __init__(self, canvas):
        self.canvas = canvas

    def draw(self, result: dict, step_index: int) -> None:
        """画第 step_index 步：三行位格 + 进位链 + 高亮。"""
        self.canvas.delete("all")     # 必须先清，否则残影
        step = result["steps"][step_index]
        # 1. 算格子尺寸（按 canvas 宽自适应）
        # 2. 画三行矩形 + 位值文字
        # 3. 画进位箭头（carry_in_each）
        # 4. 高亮当前位（step["highlight"]）
        # 5. 最后一步时画结果/溢出提示

    def play(self, result, interval_ms=600):
        """自动播放：用 root.after 驱动，可取消。"""
```

## 四、三个必须避开的坑

1. **`canvas.delete("all")` 必须放第一行**，否则每步画面叠加，看着像鬼影。
2. **`after()` 的回调要能取消**：保存 `self._after_id`，在暂停/关闭窗口时 `after_cancel`，不然关窗口会报 `invalid command name`。
3. **屏幕外剔除**：位宽 16 或格子画多了以后，只画可见区域（`if x2 > 0 and x1 < canvas_width`），否则帧率掉到卡顿。

## 五、配色建议（老师看演示时舒服）

| 元素 | 颜色 |
|---|---|
| 位格底色 | `#FFFFFF`，边框 `#D5DBE3` |
| 结果行位格 | 边框加粗 `#2F6FED` |
| 当前高亮位 | `#FFE9A8` |
| 进位=1 | `#2F6FED` 箭头 + 加粗 |
| 进位=0 | `#C9D1DA` 小圆点 |
| 溢出提示 | `#D93025`，闪烁 3 次 |
| 正常结果 | `#188038` |

## 六、交付指标

| 项 | 验收方式 |
|---|---|
| 单步完整 | 点"下一步"走完 `width+4` 步，每步画面有变化 |
| 溢出可见 | 输入 `100 + 100`（8 位），结果区红色闪烁 + 文字说明 |
| 自动播放 | 能暂停、调速、停止后不报错 |
| 演示素材 | 30 秒 gif 或 mp4 放 `images/` |
| PR 规范 | 标题 `feat(viz): ...` |

## 七、起步命令

```bash
git checkout main && git pull
git checkout -b feature/xiehaolei-viz
python core/bitops.py        # 先看一遍真实数据结构长什么样
# 写 viz/__init__.py 和 viz/anim.py 骨架
git add viz/
git commit -m "feat(viz): 完成位格绘制与进位链骨架"
git push -u origin feature/xiehaolei-viz
```
