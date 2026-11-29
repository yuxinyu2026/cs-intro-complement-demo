# 🧮 补码加减法运算模拟器 (Two's Complement Demo)

> 4 人小组"______"（组名待定）为《计算机与专业基础研讨》大作业开发的桌面演示程序。
> 用 Python + tkinter 把"原码 → 反码 → 补码"的求补过程、按位加法的进位传播、
> 双符号位溢出判定完整展开成可单步播放的动画，帮助初学者看清机器到底怎么算加法。

---

> ## ⚠️ 提交前必读（所有组员，2026-11-27 起生效）
>
> **1. 不许直接改 `main`。** 任何改动都要走分支：
> ```bash
> git checkout main && git pull
> git checkout -b docs/你的名字-做的事情     # 或 feature/xxx
> # 改文件 → git add . → git commit → git push -u origin 分支名
> ```
> 推完去 GitHub 点 **Compare & pull request**，由组长 Review 后合并。
>
> **2. commit 信息格式**：`docs:` / `feat:` / `fix:` / `design:` / `test:` + **中文简述**。
> ❌ 禁止：`Update xxx`、`修改`、`123`、`aaa`。
>
> **3. 合并只能组长做，方式选 `Merge commit`（不要 Squash）。**
>
> 完整流程与冲突处理见 [docs/团队协作手册.md](docs/团队协作手册.md)。
>
> **已经误推过 main 的**：不要 revert，立刻补一次规范的「分支 + PR」即可。

---

![主界面](images/main_ui.png)
![运行结果](images/running_result.png)

---

## 一、项目简介

十进制加法人人会算，但计算机只有 0 和 1，还要处理负数。本程序把这件事拆成五个可观察的步骤：

1. 输入两个十进制整数，选择 8 位 / 16 位；
2. 自动转成补码，负数展示"写原码 → 数值位取反 → 末位加一"全过程；
3. 按位相加，逐位显示 本位和 与 向高位的进位（进位像多米诺一样传播）；
4. 用最高位进位与次高位进位的异或判定溢出（`C_out ⊕ C_n-1`）；
5. 把结果补码解释回有符号十进制，溢出时醒目提示"结果不可信"。

与"套壳计算器"的区别：**它演示的是过程，不是结果**。

---

## 二、环境依赖

* **操作系统**：Windows 10/11（macOS / Linux 亦可）
* **Python**：3.8 及以上
* **图形库**：`tkinter`（Python 自带，**不需要 pip 安装**）
* **第三方依赖**：无

---

## 三、安装与运行

```bash
# 1. 克隆仓库
git clone https://github.com/yuxinyu2026/cs-intro-complement-demo.git

# 2. 进入目录
cd cs-intro-complement-demo

# 3. 运行主程序
python main.py
```

只验证算法引擎（不开界面）：

```bash
python core/bitops.py        # 打印一个 -5 + 3 的完整过程
python tests/verify.py       # 8 位全组合对拍（65536 组）
python tests/verify.py 16    # 16 位抽样对拍
```

---

## 四、主要功能

* **双位宽支持**：8 位（-128 ~ 127）与 16 位（-32768 ~ 32767），切换即时生效。
* **求补过程演示**：负数逐位展示 原码 → 反码 → 补码，最小负数（-128）单独提示"无原码表示"。
* **按位加法动画**：从最低位向最高位逐格高亮，同步显示本位和与进位。
* **溢出判定可视化**：双符号位异或结果直接显示，溢出时红色闪烁并给出原因。
* **单步 / 自动播放**：可暂停、可调速，便于课堂逐步讲解。
* **步骤日志**：右侧滚动输出每一步的中文说明，课后可对照复习。

---

## 五、仓库与协作记录

**仓库地址**：`https://github.com/yuxinyu2026/cs-intro-complement-demo`（Public）

**分支记录**

| 分支 | 用途 |
|---|---|
| `main` | 稳定版本，只接受 PR 合并 |
| `docs/requirements` | 需求与设计文档 |
| `feature/core-logic` | 位运算引擎（求补、加法、溢出） |
| `feature/ui-layout` | tkinter 界面布局与控件 |
| `feature/viz-anim` | 位格渲染与动画 |

**核心提交记录**（示例格式，实际提交后请替换为真实 hash）

```text
a1b2c3d [组长]   chore: 初始化仓库结构，添加 .gitignore / LICENSE / README
f4e5d6c [成员B]  docs: 完成界面设计与交互方案章节
b7a8c9d [成员C]  docs: 完成可视化设计章节
d0e1f2a [成员D]  docs: 完成知识原理与测试方案章节
c3b4a5f [组长]   feat(core): 实现补码转换与按位加法引擎
e6d7c8b [成员B]  feat(ui): 完成主窗口布局与位宽切换
k8j7h6g [成员C]  feat(viz): 实现位格渲染与进位链动画
m9n8b7v [组长]   Merge pull request #1 from feature/core-logic
x1y2z3w [组长]   fix: 解决 main 与 feature/ui-layout 在窗口初始化处的冲突
q9r8s7t [组长]   docs: 完善 README 与最终版需求文档
```

**冲突解决记录**：见 PR #__ / commit `x1y2z3w`（截图见 `images/conflict.png`）

**协作记录更正**：2026-11-24 的 `47103de Update team member name in README` 由组员直接推送到 `main`，既未走 PR，提交信息也不符合「类型: 中文简述」规范。按 [`docs/团队协作手册.md`](docs/团队协作手册.md) 第八章「不回退，补一次规范的分支 + PR」的要求，已在本分支 `docs/李国标-更正贡献者名单` 重新提交一次规范变更（`docs: 更正贡献者名单的提交方式并补协作记录`），等待组长 Review 后以 Merge commit 合并。

---

## 六、贡献者名单

| 姓名 | 角色 | 负责内容 |
|---|---|---|
| 郁鑫宇 | 项目负责人 / 核心算法 | 位运算引擎、接口定义、分支合并、冲突解决、README |
| 李国标 | UI / 交互 | 窗口布局、位格面板、按钮组、DPI 字体自适应 |
| ______ | 可视化 / 动画 | 位格高亮、进位链动画、溢出提示、步骤日志 |
| ______ | 文档 / 测试 / 演示 | 需求文档统稿、测试用例、AI 日志汇总、PPT 与录屏 |

---

## 七、开源协议

本项目采用 [MIT License](LICENSE)，欢迎用于教学与演示。
