# 缺陷记录（测试 / 质量保障岗维护）

> 规则：每条缺陷必须写清**现象 → 复现步骤 → 根因 → 修复 commit → 验证结果**，不能只写"有问题"。
> 测试岗只记录与回归验证，**不直接改 `core/bitops.py`**；确认缺陷后报给组长（郁鑫宇）跟进修复。
> **2026-12-11 更新**：BUG-02 / BUG-03 已修复（PR #8，`55215d8`）；BUG-05 在 PR #12 合并时修复（`520b04a`）；BUG-06（单步快照切片错位、溢出闪烁颜色写死、右下角步数丢失）已在最终验收中修复，并补充单步对拍防止回归；BUG-04 为接口健壮性建议，暂不修。
> 状态标记：`已修复` = 已修复并回归通过；`待评估` = 接口建议项。

| 编号 | 严重度 | 模块 | 状态 | 修复 commit |
|---|---|---|---|---|
| BUG-01 | 高 | `core/bitops.py` 求补过程 | 已修复 | `bbbf6c4`（初始化入库即含修复） |
| BUG-02 | 中 | `core/bitops.py` 求补文案（16 位） | **已修复** | `55215d8`（PR #8） |
| BUG-03 | 中 | `main.py` 步骤日志 | **已修复** | `55215d8`（PR #8） |
| BUG-04 | 低 | `core/bitops.py` 溢出接口 | 待评估 | —（接口健壮性建议） |
| BUG-05 | 高 | `ui/layout.py` 键位绑定 | **已修复** | `520b04a`（PR #12 合并时） |
| BUG-06 | 高 | `core/bitops.py` / `viz/anim.py` / `main.py` 单步与状态 | **已修复** | 待合入最终修复 PR（本地已回归通过） |

---

## BUG-01：`-128` 求补过程崩溃 / 结果与 `to_bits` 不一致（历史缺陷，已修复）

- **严重度**：高（课堂最可能输入的最小负数边界）
- **模块**：`core/bitops.py` · `to_twos_complement_steps()`

### 现象

8 位下传入最小负数 `-128` 时，求补过程抛异常，或返回的末步位串与 `to_bits(-128, 8)` 对不上；对拍脚本报：

```text
求补过程不一致（前 5 条）：
   (-128, 'exception', '求补过程与 to_bits 结果不一致')
```

### 复现步骤

1. 8 位模式，调用 `to_twos_complement_steps(-128, 8)`；
2. 旧实现按"负数 → 写原码（符号位 1 + 绝对值二进制）→ 数值位取反 → 末位加一"三步处理；
3. 旧代码用 `abs_val >> (width - 2 - i)` 拼数值位，`abs_val = 128` 在 7 个数值位里放不下，最高位被挤掉；
4. 取反加一后得到的位串与 `to_bits(-128, 8)` 的 `1000 0000` 不一致，触发 `assert result == to_bits(...)` 失败。

### 根因

`-128` 的绝对值 `128` 需要 8 个数值位，再加 1 位符号位共 9 位，超出 8 位位宽；**8 位下 `-128` 根本没有原码和反码表示**（这正是"补码比原码多表示一个负数"的原因）。旧实现没有为最小负数开特例，硬套原码→反码→补码公式必然越界。

### 修复方案与 commit

- 增加最小负数特例分支：当 `value == -(1 << (width - 1))` 时，直接给出补码位串并标注"无原码/反码表示"，不再走取反加一；
- 修复落在初始化提交 **`bbbf6c4`**（`chore: 初始化仓库结构（文档 / 核心引擎 / 对拍脚本 / MIT 协议）`），仓库自首个提交起即包含该特例分支。

### 验证结果

- `python tests/verify.py`：8 位全组合 65536 组，加法对拍、求补对拍全部一致 ✅；
- `python tests/verify.py 16`：16 位抽样 20049 组全部一致 ✅；
- 专项：`to_twos_complement_steps(-128, 8)` 返回 2 步，末步 `1000 0000`；`to_twos_complement_steps(-32768, 16)` 返回 2 步，末步 `1000 0000 0000 0000`。

---

## BUG-02：16 位最小负数求补文案写死 `1000 0000`，与 16 位补码不符（已修复）

- **严重度**：中（不影响计算结果，但演示文案误导）
- **模块**：`core/bitops.py` · `to_twos_complement_steps()` 特例分支说明文案

### 现象

16 位下传入 `-32768`，位串本身正确（`1000 0000 0000 0000`），但步骤说明文字里把补码写死成 8 位的 `1000 0000`：

```text
v=-32768 w=16 [① 最小负数特例] -32768 在 16 位下没有原码和反码表示
（|-32768|=32768 需要 15 个数值位，再加符号位就超宽），补码直接规定为 1000 0000
```

### 复现步骤

1. 运行：

   ```python
   from core.bitops import to_twos_complement_steps, bits_to_str
   for s in to_twos_complement_steps(-32768, 16):
       print(s["title"], s["note"])
   ```

2. 观察 `note` 末尾：无论 8 位还是 16 位，都硬编码了字符串 `1000 0000`；
3. 对比正确位串：`bits_to_str(to_bits(-32768, 16))` 应为 `1000 0000 0000 0000`。

### 根因

`core/bitops.py` 第 93 行附近的特例 `note` 用 f-string 拼说明时，补码位串是手写常量 `1000 0000`，没有根据 `width` 用 `bits_to_str(bits)` 生成；位宽切到 16 位后文案未同步。

### 建议修复（交组长评估，测试岗不改 core）

把 note 中写死的 `1000 0000` 替换为 `bits_to_str(bits)`，使文案随位宽自动生成；8 位仍显示 `1000 0000`，16 位显示 `1000 0000 0000 0000`。

### 验证结果（修复后应回归）

- `python tests/verify.py 16` 求补对拍仍全部一致；
- `-32768` 的说明文案末尾位串与 `to_bits(-32768, 16)` 一致。

**状态：已修复（PR #8 / `55215d8`），8 位与 16 位对拍及文案回归通过。**

---

## BUG-03：两负数相加时，步骤日志只展示第一个负数的求补过程（已修复）

- **严重度**：中（演示时第二个负数的求补过程缺失）
- **模块**：`main.py` · `refresh_log()`

### 现象

输入两个负数（如 `a=-5, b=-3`，8 位），右侧"步骤日志"只输出 `a=-5` 的原码→反码→补码过程，`b=-3` 的求补过程被跳过。

### 复现步骤

1. 启动 `python main.py`，位宽选 8；
2. 输入 `a = -5`，`b = -3`，点"计算"；
3. 打开步骤日志，只看到 `-- -5 的求补过程 --` 及其三步，没有 `-- -3 的求补过程 --`。

### 根因

`main.py` 的 `refresh_log()` 中遍历 `(self.result["a"], self.result["b"])` 时，命中第一个负数打印后立即 `break`（`main.py` 第 271–276 行），第二个负数不再处理：

```python
for v in (self.result["a"], self.result["b"]):
    if v < 0:
        self.log.insert(...)
        for s in to_twos_complement_steps(v, ...):
            ...
        break   # ← 此处导致 b 为负数时被忽略
```

### 建议修复（交组长 / UI 岗评估）

去掉 `break`，让两个输入分别为负时都打印各自的求补过程；或先判断 `a < 0`、再判断 `b < 0` 分别输出。

### 验证结果（修复后应回归）

- `a=-5, b=-3` 日志中 `-5`、`-3` 两段求补过程都出现；
- `python tests/verify.py` 核心引擎对拍不受影响，仍全绿。

**状态：已修复（PR #8 / `55215d8`），两负数均正常展示求补过程。**

---

## BUG-04：`check_overflow()` 形参 `result` 未参与判定，传入错误结果也被忽略（待修复，接口健壮性建议）

- **严重度**：低（当前调用路径传入的是正确结果，未造成误判；但接口语义有坑）
- **模块**：`core/bitops.py` · `check_overflow()`

### 现象

`check_overflow(a, b, result, width)` 声明了 `result` 形参，但函数体只用 `exact = a + b` 判定溢出，`result` 从未被读取；即使传入与加法无关的错误值，也不影响返回结果：

```python
check_overflow(1, 1, 999, 8)   # 返回 False；999 根本不在 8 位范围，形参被忽略
```

### 复现步骤

1. 运行：

   ```python
   from core.bitops import check_overflow
   print(check_overflow(1, 1, 999, 8))   # False，第三个参数 999 未被使用
   ```

2. 对照接口注释：形参命名为 `result`，调用方容易误以为函数会"用结果符号复核溢出"；
3. 实际溢出判定只依赖 `a + b` 是否落在 `[lo, hi]` 区间，`result` 是冗余未用形参。

### 根因

数学判溢出的实现选择了"按精确和 `a+b` 是否越界"，没有使用截断后的结果；`result` 形参是早期双实现互证设计留下的接口痕迹，后续既未使用也未在文档中说明。

### 建议修复（交组长评估）

二选一：
1. 让函数真正使用 `result`（结合截断后结果的符号位做同号异号复核），消除冗余形参；或
2. 在 docstring 中明确 `result` 暂不参与判定、溢出以 `a+b` 的精确范围为准，并视后续接口兼容情况清理形参。

### 验证结果（修复后应回归）

- `tests/verify.py` 第 59 行的 `check_overflow` 复核仍与硬件判定一致；
- 8 位、16 位对拍全部一致 ✅。

**状态：待评估 / 接口建议项（当前调用路径无误，暂不改动接口签名）。**

---

## BUG-05：`ui/layout.py` 绑定 `<ISO_Left_Tab>` 导致 Windows 下窗口无法启动（已修复）

- **严重度**：高（阻塞程序启动）
- **模块**：`ui/layout.py` · `_wire_tab_order()`

### 现象

合并 PR #12 与 #13 后，在 Windows 上运行 `python main.py` 或 `python tools/shoot_ui.py` 时，窗口未打开即抛出 `TclError: bad event type or keysym "ISO_Left_Tab"`。

### 根因

`<ISO_Left_Tab>` 是 X11（Linux）下的 Shift+Tab 键名，Windows 版 Tk 不识别该 keysym，直接调用 `widget.bind("<ISO_Left_Tab>", ...)` 会触发 `TclError`。

### 修复方案与验证

- 对 `<ISO_Left_Tab>` 的绑定加 `try ... except tk.TclError: pass` 兜底，仅在支持的平台生效（commit `520b04a`）；
- 验证：Windows 下 `python main.py` 与 `python tools/shoot_ui.py` 正常启动并生成全部截图。

---

## BUG-06：单步快照位串切片写反、溢出闪烁未变色与右下角步数未刷新（已修复）

- **严重度**：高（课堂点击「下一步」单步演示时“和”行错位，且溢出演示不闪烁）
- **模块**：`core/bitops.py` · `add_steps()` / `viz/anim.py` · `TapeRenderer` / `main.py` · `draw_steps()`

### 现象

1. 点击「下一步」进入逐位相加阶段时，`core/bitops.py` 的 `partial_sum` 写成了 `sum_bits[:pos + 1] + [None] * pos`，8 位第 1 步（`pos = 7`）拼出 15 个格子，随后一路缩到 1 格；且最小负数说明文案写着 `需要 {width - 1} 个数值位`（应为 `{width}`）；
2. `viz/anim.py` 的 `_draw_result` 两个分支在 `overflow=True` 时均返回 `self.COLORS["red"]`，重绘 6 次但颜色不变；且逐位相加阶段一次性画出了所有位的进位箭头；
3. `main.py` 合并后漏掉了 `self.ui.set_status(...)` 调用，右下角“第 x / N 步”空白。

### 修复方案与验证

- `core/bitops.py` 修正为 `partial_sum = [None] * pos + sum_bits[pos:]`，按当前计算进度返回可见进位链，修正最小负数文案为 `{width}`；
- `viz/anim.py` 补齐位权标注、改为“红底白字 ↔ 浅红底红字”警报胶囊闪烁，并接入 `Theme` 字体缩放；
- `main.py` 恢复右下角步数显示（溢出阶段同步标红），切步与关窗时取消挂起定时器；
- `tests/verify.py` 新增对全部中间步骤 `steps` 长度与每步 `sum_bits` 的断言，重跑 8 位 65536 组、16 位 20049 组全部通过 ✅。

---

## 附：对拍基线

| 命令 | 用例数 | 结果 | 证据 |
|---|---|---|---|
| `python tests/verify.py` | 65536 | 加法 / 求补全部一致 ✅ | `images/test_result.png` |
| `python tests/verify.py 16` | 20049 | 加法 / 求补全部一致 ✅ | `images/test_result.png` |
