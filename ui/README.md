# ui/ 目录说明（李国标负责 · UI / 交互）

> 状态：**已交付**（分支 `feature/liguobiao-ui`）。界面层只搭界面、收输入、暴露句柄；
> 算法在 `core/bitops.py`，位格渲染由 `main.py` 消费 `add_steps()` 的 state 完成。

## 一、文件

```text
ui/
├── __init__.py       # 包说明
├── layout.py         # 主窗口 1250×760 三区布局：顶部输入 / 中部 Canvas / 右侧日志
├── theme.py          # 颜色、Microsoft YaHei UI 字体、DPI 缩放、ttk 样式
└── validation.py     # 输入校验：非数字、超出 8/16 位范围 -> InputError
```

`main.py` 里的 `ComplementApp` 持有 `AppLayout`，把控件与业务接起来；截图脚本是
`tools/shoot_ui.py`（纯标准库，一次生成主界面 / 非法输入 / 16 位模式等截图）。

## 二、对外句柄（main.py / 截图脚本按名字取）

| 属性 | 类型 | 用途 |
|---|---|---|
| `entry_a` / `entry_b` | `ttk.Entry` | 两个操作数输入框（右对齐） |
| `width_var` / `width_box` | `StringVar` / `ttk.Combobox` | 位宽 8 / 16 |
| `btn_calc` / `btn_reset` | `ttk.Button` | 计算 / 重置 |
| `canvas` | `tk.Canvas` | 位格画布，渲染层只往这里画 |
| `log` | `tk.Text` | 右侧步骤日志，可滚动、可复制 |
| `btn_prev` / `btn_next` / `btn_all` | `ttk.Button` | 单步控制 |
| `status_var` / `status_label` | `StringVar` / `ttk.Label` | 底部“第 x / N 步” |
| `show_error()` / `clear_error()` | 方法 | 红字提示 + 输入框标红 / 撤销 |
| `set_status()` | 方法 | 更新步数，溢出时切红色样式 |

界面层**不判断溢出**，只负责把 `main.py` 传进来的文案显示出来。

## 三、DPI 字体自适应（theme.py）

```python
scale = float(root.tk.call("tk", "scaling")) / 1.33   # 1.33 是 Windows 100% 的基准
scale = max(0.8, min(2.0, scale))                    # 必须限幅，否则 150% 下字体炸掉

def font(size, bold=False):
    px = max(8, int(round(size * scale)))
    return ("Microsoft YaHei UI", px, "bold" if bold else "normal")
```

所有控件（含 Canvas 文字、日志、下拉列表）都走 `Theme.font()`，中文统一
`Microsoft YaHei UI`，位串用 `Consolas` 等宽对齐。

## 四、输入校验（validation.py）

* 只接受 `^[+-]?\d+$`：空串、`abc`、`1.5`、`1e3` 都抛 `InputError`；
* 按位宽检查范围：8 位 `-128 ~ 127`，16 位 `-32768 ~ 32767`；
* `main.py` 捕获后调用 `layout.show_error()` 标红 + `messagebox.showerror()` 弹提示，
  保留上一次的有效结果，程序不崩。

## 五、三个坑的处理

1. **`pack` / `grid` 不混用**：`ui/layout.py` 全文件只用 `grid`（`Select-String` 可验证无 `.pack(`）；
2. **不改 `core/`**：只调用 `add_steps()` / `to_twos_complement_steps()`，范围常量只用于提示文案；
3. **拉伸自适应**：Canvas 放在 `weight=1` 的容器里并 `sticky="nsew"`，`main.py` 绑 `<Configure>`
   做 45ms 防抖重绘；窗口 `minsize(1000, 640)` 防止拖太小。

另外：日志 `tk.Text` 的 Tab 被重定向到下一个控件（`_wire_tab_order`），不会往日志里插制表符。
日志同时是**只读**的：`<Key>` 拦掉输入 / 退格 / 删除 / 粘贴，`<<Paste>>`、`<<Cut>>`、`<<Clear>>`
与 X11 中键也单独兜底；只保留 `Ctrl+C`、`Ctrl+A`、`Ctrl+Insert` 和方向键，课堂演示误触改不乱文字。

## 六、截图（已入库）

| 文件 | 内容 |
|---|---|
| `images/main_ui.png` | 主界面：`-5 + 3`，8 位，展开到末步（右侧日志 + 位格） |
| `images/invalid_input.png` | 非法输入：`a = abc`，输入框标红 + 红字提示 + 原生弹窗 |
| `images/main_ui_16bit.png` | 16 位模式：`-300 + 258` |
| `images/width16.png` | 同 16 位模式（`ui/README` 约定名，内容一致） |
| `images/main_ui_overflow.png` | 溢出：`100 + 100`，红色“结果不可信” |
| `images/twos_complement_steps.png` | 单步：第 2 步，展示 -5 的求补 |

重新生成：

```bash
python tools/shoot_ui.py
```

脚本会声明 DPI 感知并把 Tk 缩放固定回 100% 基准，输出就是 1250×760 的窗口客户区，
不会因本机 125% 缩放变成 1565×990 的放大截图。

## 七、自测清单

```bash
python main.py                 # 窗口正常打开
python tools/ui_smoke.py       # 启动 / 拉伸 / Tab / 日志只读 / abc / 128 一次跑完
python -m py_compile ui/layout.py ui/theme.py ui/validation.py main.py tools/ui_smoke.py
python tools/shoot_ui.py       # 6 张截图重新生成
```

- [x] `python main.py` 起窗口无 traceback（Windows 实机）
- [x] 拖边缘放大 / 缩小，位格跟着重排、不错位
- [x] `abc`、`128`（超出 8 位）、空值都有提示且不崩
- [x] 8 / 16 位切换正常，范围提示同步
- [x] Tab / Shift+Tab 焦点顺序完整（含自动播放、调速）
- [x] 日志只读但可复制（Ctrl+C / Ctrl+Insert）
- [x] 3 张交付截图进 `images/`
- [x] `python tools/ui_smoke.py` 全 PASS

## 八、Review 复核（2026-12-13）

| Review 意见 | 处理 |
|---|---|
| `_tab_order` 漏了后来加上的 `btn_play` / `speed_scale` | 主线 `620e099` 已补入；本次改为按属性探测追加，viz 控件以后增减都不会漏或崩 |
| 右侧日志 `tk.Text` 可编辑，课堂演示会改乱 | 键盘写入已拦；本次补堵 `<<Paste>>` / `<<Cut>>` / `<<Clear>>` / X11 中键，保留 `Ctrl+C`、`Ctrl+A`、`Ctrl+Insert` |
| 提 PR 前没在 Windows 实机跑过 | 新增 `tools/ui_smoke.py`，一条命令覆盖启动、拉伸、Tab、日志只读、`abc` / `128` 弹窗 |
