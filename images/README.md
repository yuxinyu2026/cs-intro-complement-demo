# images/ 目录说明

README 与设计文档里引用的图片都放在这里，**用相对路径**（如 `images/main_ui.png`），
不要用 `C:\...` 绝对路径，否则别人 clone 下来图片全是裂的。

## 文件清单

| 文件名 | 用在哪 | 要求 | 负责人 |
|---|---|---|---|
| `main_ui.png` | README 首屏 | 主界面：1250×760 窗口客户区，顶部输入 / 中部画布 / 右侧日志 | 李国标 ✅ |
| `invalid_input.png` | README / 设计文档 4.4 | 非法输入 `abc`：输入框标红 + 红字提示 + 原生弹窗 | 李国标 ✅ |
| `main_ui_16bit.png` | 设计文档 4.4 | 16 位模式 `-300 + 258`，20 步 | 李国标 ✅ |
| `width16.png` | `ui/README` 约定名 | 与 `main_ui_16bit.png` 内容一致 | 李国标 ✅ |
| `main_ui_overflow.png` | README 功能演示 | `100 + 100` 溢出时红色"结果不可信" | 李国标 ✅ |
| `twos_complement_steps.png` | 设计文档 / PPT | 单步到第 2 步，展示 -5 的求补过程 | 李国标 ✅ |
| `conflict.png` | README 协作记录 | VS Code 里 `<<<<<<< HEAD` 冲突截图（Git 30% 分的证据） | 组长 |
| `test_result.png` | README / 设计文档 | 对拍脚本输出"全部一致"的控制台截图 | 测试岗 |
| `git_graph.png` | README / PPT | 分支与合并的可视化（GitHub Network 或 `git log --graph`） | 组长 |

> 界面相关截图由 `python tools/shoot_ui.py` 一键生成，输出为 1250×760 的窗口客户区，
> 不会因本机 DPI 缩放产生放大 / 模糊的图片。

## 截图小技巧

- 界面截图统一用 `python tools/shoot_ui.py`，不要手截（会出现桌面杂物、窗口偏移）；
- 截图前把窗口保持 1250×760，避免拉伸后位格大小与文档不一致；
- 不要用手机拍屏幕（有水波纹，评委会觉得不认真）。
