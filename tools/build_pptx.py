# -*- coding: utf-8 -*-
"""生成答辩演示 PPT（12 页，16:9）。

运行： python tools/build_pptx.py
输出： docs/答辩演示.pptx
"""
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "images")
OUT = os.path.join(ROOT, "docs", "答辩演示.pptx")

FONT = "Microsoft YaHei UI"
MONO = "Consolas"

DARK = RGBColor(0x1F, 0x29, 0x33)
BODY = RGBColor(0x3E, 0x4C, 0x59)
MUTED = RGBColor(0x6B, 0x77, 0x85)
ACCENT = RGBColor(0x2F, 0x6F, 0xED)
GREEN = RGBColor(0x18, 0x80, 0x38)
RED = RGBColor(0xD9, 0x30, 0x25)
LIGHT = RGBColor(0xF5, 0xF7, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

W, H = Inches(13.333), Inches(7.5)
TOTAL = 12


def set_font(run, name=FONT, size=18, bold=False, color=BODY):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", name)


def new_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_box(slide, x, y, w, h, fill=None, line=None):
    from pptx.enum.shapes import MSO_SHAPE
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    shp.adjustments[0] = 0.04
    shp.shadow.inherit = False
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.text_frame.text = ""
    return shp


def header(slide, title, tag=None, idx=None):
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), W, Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ACCENT
    bar.line.fill.background()
    bar.shadow.inherit = False

    tb = slide.shapes.add_textbox(Inches(0.72), Inches(0.42), Inches(10.4), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    set_font(r, size=29, bold=True, color=DARK)

    line = slide.shapes.add_shape(1, Inches(0.75), Inches(1.20), Inches(0.9), Inches(0.045))
    line.fill.solid()
    line.fill.fore_color.rgb = ACCENT
    line.line.fill.background()
    line.shadow.inherit = False

    if tag:
        tb2 = slide.shapes.add_textbox(Inches(10.9), Inches(0.52), Inches(1.9), Inches(0.4))
        p2 = tb2.text_frame.paragraphs[0]
        p2.alignment = PP_ALIGN.RIGHT
        r2 = p2.add_run()
        r2.text = tag
        set_font(r2, size=12, color=MUTED)

    if idx:
        tb3 = slide.shapes.add_textbox(Inches(11.9), Inches(6.95), Inches(1.0), Inches(0.35))
        p3 = tb3.text_frame.paragraphs[0]
        p3.alignment = PP_ALIGN.RIGHT
        r3 = p3.add_run()
        r3.text = f"{idx} / {TOTAL}"
        set_font(r3, size=11, color=MUTED)


def bullets(slide, x, y, w, h, items, size=17, space=10, color=BODY, anchor=None):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    if anchor is not None:
        tf.vertical_anchor = anchor
    first = True
    for item in items:
        if isinstance(item, tuple):
            text, lvl = item
        else:
            text, lvl = item, 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        p.space_after = Pt(space)
        r = p.add_run()
        r.text = ("• " if lvl == 0 else "– ") + text
        set_font(r, size=size - 3 * lvl, color=color)
    return tb


def code_block(slide, x, y, w, h, lines, size=14):
    box = add_box(slide, x, y, w, h, fill=LIGHT)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.22)
    tf.margin_top = Inches(0.14)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    first = True
    for ln in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(2)
        r = p.add_run()
        r.text = ln
        set_font(r, name=MONO, size=size, color=DARK)
    return box


def table(slide, x, y, w, rows, col_w, header_size=14, body_size=13, row_h=0.42):
    nrow, ncol = len(rows), len(rows[0])
    shape = slide.shapes.add_table(nrow, ncol, x, y, w, Inches(row_h * nrow))
    tbl = shape.table
    total = sum(col_w)
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = Emu(int(w * cw / total))
    for ri, row in enumerate(rows):
        tbl.rows[ri].height = Inches(row_h)
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = ""
            cell.margin_left = Inches(0.10)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            if ri == 0:
                set_font(r, size=header_size, bold=True, color=WHITE)
                cell.fill.solid()
                cell.fill.fore_color.rgb = ACCENT
            else:
                set_font(r, size=body_size, color=DARK)
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if ri % 2 else LIGHT
    return tbl


def picture(slide, name, x, y, w):
    path = os.path.join(IMG, name)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    return slide.shapes.add_picture(path, x, y, width=w)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H

    # ---------------------------------------------------------------- 1 封面
    s = new_slide(prs)
    bg = s.shapes.add_shape(1, Inches(0), Inches(0), W, Inches(2.6))
    bg.fill.solid(); bg.fill.fore_color.rgb = ACCENT
    bg.line.fill.background(); bg.shadow.inherit = False

    tb = s.shapes.add_textbox(Inches(0.9), Inches(0.85), Inches(11.6), Inches(1.0))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "补码加减法运算模拟器"
    set_font(r, size=44, bold=True, color=WHITE)

    tb = s.shapes.add_textbox(Inches(0.92), Inches(1.75), Inches(11.6), Inches(0.6))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "Two's Complement Demo  ·  让机器怎么算加法「看得见」"
    set_font(r, size=19, color=RGBColor(0xE3, 0xEC, 0xFF))

    bullets(s, Inches(0.95), Inches(3.15), Inches(11.4), Inches(2.6), [
        "课程：计算机与专业基础研讨 · 期末大作业答辩",
        "技术栈：Python 3.8+ / tkinter / 纯标准库、零第三方依赖",
        "小组成员（第 18 组）：郁鑫宇 · 李国标 · 谢浩雷 · 冯思杭 · 李家乐",
    ], size=18, space=14)

    tb = s.shapes.add_textbox(Inches(0.95), Inches(6.35), Inches(6), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "2026-12-13"
    set_font(r, size=14, color=MUTED)

    tb = s.shapes.add_textbox(Inches(6.6), Inches(6.35), Inches(6), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "汇报人：冯思杭　学号：2610251365"
    set_font(r, size=14, color=DARK)
    notes(s, "开场 10 秒：我们组做的不是计算器，是把补码运算的每一步摊开给人看。")

    # ---------------------------------------------------------------- 2 痛点与答案
    s = new_slide(prs)
    header(s, "为什么要做这个：三个「看不懂」", "背景与痛点", 2)

    add_box(s, Inches(0.72), Inches(1.60), Inches(5.75), Inches(4.0), fill=LIGHT)
    bullets(s, Inches(0.98), Inches(1.72), Inches(5.3), Inches(3.76), [
        "负数为什么要绕一道「取反加一」？",
        "进位是怎么一位一位传上去的？",
        "两个正数相加，结果怎么突然变成负数？",
        "（现有计算器工具只给结果，不给过程）",
    ], size=17, space=16, anchor=MSO_ANCHOR.MIDDLE)

    add_box(s, Inches(6.85), Inches(1.60), Inches(5.75), Inches(4.0), fill=WHITE, line=ACCENT)
    tb = s.shapes.add_textbox(Inches(7.12), Inches(1.74), Inches(5.2), Inches(0.5))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "我们的答案：把过程拆成 5 步"
    set_font(r, size=17, bold=True, color=ACCENT)
    bullets(s, Inches(7.12), Inches(2.28), Inches(5.25), Inches(3.15), [
        "十进制 → 补码（含求补全过程）",
        "按位相加，逐格高亮",
        "进位链传播可视化",
        "双符号位溢出判定",
        "结果回读：补码 → 有符号十进制",
    ], size=16, space=12, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "先抛出三个真实困惑，再给出我们的五步拆解——这就是产品的定位。")

    # ---------------------------------------------------------------- 3 原理①
    s = new_slide(prs)
    header(s, "知识原理（一）：补码与「减法转加法」", "知识原理", 3)
    code_block(s, Inches(0.72), Inches(1.55), Inches(6.6), Inches(1.02), [
        "x 的补码 = x + 2^n     ( x < 0 )",
        "x 的补码 = x           ( 0 ≤ x < 2^(n-1) )",
    ], size=16)
    bullets(s, Inches(0.72), Inches(2.95), Inches(6.5), Inches(3.1), [
        "负数的补码 = 原码除符号位外各位取反、末位加一",
        "关键一步：a - b = a + (-b)",
        "所以只需要「加法器 + 求补器」，不必单独做减法电路",
        "本程序也因此不设减法模式：减法用输入负数表示",
    ], size=16, space=13)

    add_box(s, Inches(7.6), Inches(1.55), Inches(5.0), Inches(3.35), fill=LIGHT)
    tb = s.shapes.add_textbox(Inches(7.85), Inches(1.72), Inches(4.5), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "例：-5 + 3 = -2"
    set_font(r, size=16, bold=True, color=DARK)
    code_block(s, Inches(7.85), Inches(2.25), Inches(4.5), Inches(2.35), [
        "  -5  →  1111 1011",
        "   3  →  0000 0011",
        "  ─────────────────",
        "  和  →  1111 1110",
        "",
        "1111 1110 = -2",
    ], size=15)
    notes(s, "强调补码的核心优势：一套加法器通吃加减法。")

    # ---------------------------------------------------------------- 4 原理②
    s = new_slide(prs)
    header(s, "知识原理（二）：怎么会溢出", "知识原理", 4)
    code_block(s, Inches(0.72), Inches(1.55), Inches(6.4), Inches(1.25), [
        "overflow = C_out ⊕ C_n-1",
        "两个同号数相加，结果变号 ⇒ 溢出",
    ], size=16)
    table(s, Inches(0.72), Inches(3.05), Inches(6.4), [
        ["位宽", "可表示范围", "编码数"],
        ["8 位", "-128 ~ 127", "256"],
        ["16 位", "-32768 ~ 32767", "65536"],
    ], col_w=[1.1, 2.2, 1.0], row_h=0.46)

    bullets(s, Inches(0.72), Inches(5.05), Inches(6.4), Inches(1.6), [
        "最小负数没有原码 / 反码表示：|−128| 需 8 个数值位，加符号位就超宽",
    ], size=15)

    add_box(s, Inches(7.55), Inches(1.55), Inches(5.05), Inches(3.95), fill=LIGHT)
    tb = s.shapes.add_textbox(Inches(7.8), Inches(1.70), Inches(4.6), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "例：100 + 100（8 位）"
    set_font(r, size=16, bold=True, color=DARK)
    code_block(s, Inches(7.8), Inches(2.20), Inches(4.55), Inches(1.85), [
        " 100  →  0110 0100",
        " 100  →  0110 0100",
        " ──────────────────",
        " 和   →  1100 1000",
        "        = -56  ✗",
    ], size=15)
    tb = s.shapes.add_textbox(Inches(7.8), Inches(4.25), Inches(4.6), Inches(1.1))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = "C_out = 0，C_n-1 = 1 → 异或为 1 → 溢出，结果不可信"
    set_font(r, size=15, color=RED)
    notes(s, "溢出是本项目的教学高光：正数加正数得到负数，学生最容易懵的点。")

    # ---------------------------------------------------------------- 5 功能总览
    s = new_slide(prs)
    header(s, "六个功能：全部可现场演示", "功能总览", 5)
    table(s, Inches(0.72), Inches(1.55), Inches(11.9), [
        ["编号", "功能", "用户可见表现"],
        ["F1", "双位宽切换", "下拉选 8 / 16 位，切换即重算，越界弹窗提示"],
        ["F2", "求补过程演示", "日志区展开「写原码 → 取反 → 末位加一」，最小负数走特例"],
        ["F3", "按位相加与进位链", "三行位格 + 顶部补码位权标注（符号位标红），当前位高亮，位间 ↑ 渐进亮起"],
        ["F4", "单步与自动播放", "上一步 / 下一步 / 全部展开 / 自动播放 + 速度滑块；右下角「第 x / N 步」"],
        ["F5", "溢出判定与提示", "显示 C_out、C_n-1 与异或结果；溢出时红框闪烁、右下角标红"],
        ["F6", "步骤日志", "右侧日志输出中文说明与负数求补全过程，可滚动、可复制"],
    ], col_w=[0.7, 2.2, 7.4], header_size=14.5, body_size=13.5, row_h=0.62)
    tb = s.shapes.add_textbox(Inches(0.75), Inches(6.55), Inches(11.5), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "说明：文档里写的 6 个功能与代码一一对应，均可当场点开验证"
    set_font(r, size=13, color=MUTED)
    notes(s, "这一页是评分点：文档功能数必须等于代码功能数。")

    # ---------------------------------------------------------------- 6 演示①
    s = new_slide(prs)
    header(s, "演示一：-5 + 3，看清三行位格", "功能演示", 6)
    picture(s, "main_ui.png", Inches(0.72), Inches(1.60), Inches(7.85))
    bullets(s, Inches(8.85), Inches(1.75), Inches(3.75), Inches(4.8), [
        ("a = 1111 1011，正是 -5 的补码", 0),
        ("b = 0000 0011", 0),
        ("和 = 1111 1110 → -2", 0),
        ("顶部标注补码位权，符号位 -128 标红", 0),
        ("位格间 ↑ 为进位，· 为无进位", 0),
        ("右侧日志同步给出 -5 的求补三步", 0),
    ], size=14, space=11, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "现场操作（与演示当天清单一致）：默认 -5、3 直接点「全部展开」→ 指中间三行与位权讲进位链 → 直接点「自动播放」从第 1 步播到末步。")

    # ---------------------------------------------------------------- 7 演示②
    s = new_slide(prs)
    header(s, "演示二：求补过程，一步一步来", "功能演示", 7)
    picture(s, "twos_complement_steps.png", Inches(0.72), Inches(1.60), Inches(7.85))
    bullets(s, Inches(8.85), Inches(1.75), Inches(3.75), Inches(4.8), [
        ("① 写原码：符号位 1 + |−5| = 101", 0),
        ("② 数值位取反 → 反码", 0),
        ("③ 末位加一 → 补码 1111 1011", 0),
        ("最小负数（-128 / -32768）单独提示无原码表示", 0),
    ], size=14, space=11, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "现场操作：点完「全部展开」后，右侧日志里就是完整三步，不用再单步点；讲的时候手指日志往下走即可。")

    # ---------------------------------------------------------------- 8 演示③
    s = new_slide(prs)
    header(s, "演示三：100 + 100，溢出长什么样", "功能演示", 8)
    picture(s, "main_ui_overflow.png", Inches(0.72), Inches(1.60), Inches(7.85))
    bullets(s, Inches(8.85), Inches(1.75), Inches(3.75), Inches(4.8), [
        ("两个正数相加，和为 1100 1000", 0),
        ("按有符号解释却是 -56", 0),
        ("红框闪烁给出 C_out(0) ⊕ C_n-1(1) = 1", 0),
        ("右下角状态同步标红，结论「结果不可信」", 0),
    ], size=14, space=11, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "现场操作（与演示当天清单一致）：a、b 都改成 100 → 点「计算」→ 点「全部展开」，红框开始闪；等它闪完再讲「结果不可信」，别抢话。")

    # ---------------------------------------------------------------- 9 技术方案
    s = new_slide(prs)
    header(s, "技术方案：一层算、一层画、一层验", "技术方案", 9)
    table(s, Inches(0.72), Inches(1.60), Inches(11.9), [
        ["层次", "文件", "职责"],
        ["算法层", "core/bitops.py", "求补、按位加法、进位链、溢出判定；不导入 tkinter"],
        ["界面层", "ui/layout.py", "窗口与控件、输入校验、单步与自动播放控制"],
        ["渲染层", "viz/anim.py", "位格绘制、补码位权标注、进位链、溢出红框"],
        ["验证层", "tests/verify.py", "与 Python 内建整数全量对拍"],
    ], col_w=[1.4, 2.4, 6.4], header_size=14.5, body_size=13.5, row_h=0.6)

    add_box(s, Inches(0.72), Inches(4.85), Inches(11.9), Inches(1.18), fill=LIGHT)
    tb = s.shapes.add_textbox(Inches(0.98), Inches(4.95), Inches(11.4), Inches(1.0))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "关键设计：界面层只消费 state，不重算任何算法"
    set_font(r, size=15, bold=True, color=ACCENT)
    p2 = tf.add_paragraph()
    p2.space_before = Pt(6)
    r2 = p2.add_run()
    r2.text = "位串、进位、溢出全部来自 add_steps() 的同一份快照 —— 画面上看到的，一定就是引擎算出来的。"
    set_font(r2, size=14, color=BODY)
    notes(s, "重点讲「单一数据源」：渲染层不自己算，避免两套算法不一致。")

    # ---------------------------------------------------------------- 10 质量保障
    s = new_slide(prs)
    header(s, "怎么证明它是对的：双实现互证 + 全量对拍", "质量保障", 10)
    code_block(s, Inches(0.72), Inches(1.55), Inches(6.5), Inches(2.65), [
        "# 硬件判溢出：最高位进位 ⊕ 次高位进位",
        "overflow = bool(c_out ^ c_last)",
        "",
        "# 数学判溢出：真实和是否超出位宽范围",
        "overflow_by_math = check_overflow(a, b, sum, width)",
        "",
        "assert overflow == overflow_by_math",
    ], size=13.5)

    table(s, Inches(0.72), Inches(4.45), Inches(6.5), [
        ["范围", "用例数", "结果"],
        ["8 位全组合", "65536", "全部一致"],
        ["16 位抽样", "20049", "全部一致"],
    ], col_w=[2.2, 1.4, 1.4], row_h=0.48)

    add_box(s, Inches(7.55), Inches(1.55), Inches(5.05), Inches(4.05), fill=WHITE, line=RED)
    tb = s.shapes.add_textbox(Inches(7.82), Inches(1.72), Inches(4.55), Inches(0.9))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = "对拍抓到的真 Bug"
    set_font(r, size=16, bold=True, color=RED)
    bullets(s, Inches(7.82), Inches(2.48), Inches(4.55), Inches(2.95), [
        "AI 写的求补代码在 -128 处直接抛异常",
        "根因：8 位下 -128 没有原码 / 反码表示",
        "修法：最小负数走特例分支",
        "只测 -5 和 -127 的话，这个 Bug 会带上讲台",
    ], size=13.5, space=11, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "卖点：不是「我们写对了」，而是「我们有证据证明它对了」。")

    # ---------------------------------------------------------------- 11 分工
    s = new_slide(prs)
    header(s, "五人分工：每人有可验收的交付物", "团队协作", 11)
    table(s, Inches(0.72), Inches(1.55), Inches(11.9), [
        ["成员", "角色", "主要负责"],
        ["郁鑫宇", "项目负责人 / 核心算法", "state 接口、求补与加法引擎、对拍脚本、合并与冲突"],
        ["李国标", "UI / 交互设计", "`ui/layout.py` 窗口布局、输入校验、DPI 与主题"],
        ["谢浩雷", "可视化 / 渲染", "`viz/anim.py` 位格绘制、位权标注、进位链与溢出红框"],
        ["冯思杭", "文档 / 答辩演示", "设计文档统稿、AI 日志、PPT 与现场讲解"],
        ["李家乐", "测试 / 质量保障", "测试用例、缺陷表、对拍结果归档、素材整理"],
    ], col_w=[1.6, 2.9, 7.2], header_size=14.5, body_size=13.5, row_h=0.66)
    tb = s.shapes.add_textbox(Inches(0.75), Inches(6.35), Inches(11.5), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    r = tf.paragraphs[0].add_run()
    r.text = "原「文档 / 测试 / 演示」一人扛三块，已拆成两岗，避免单点拥堵"
    set_font(r, size=13, color=MUTED)
    notes(s, "分工页重点说：每个人的活都能在仓库里找到证据。")

    # ---------------------------------------------------------------- 12 Git + AI
    s = new_slide(prs)
    header(s, "协作流程与 AI 使用心得", "协作 / 反思", 12)

    add_box(s, Inches(0.72), Inches(1.55), Inches(5.75), Inches(3.95), fill=LIGHT)
    tb = s.shapes.add_textbox(Inches(0.98), Inches(1.72), Inches(5.2), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "Git：分支 + PR + Merge commit"
    set_font(r, size=16, bold=True, color=ACCENT)
    bullets(s, Inches(0.98), Inches(2.30), Inches(5.25), Inches(3.7), [
        "禁止直推 main，一律走 feature / docs 分支",
        "commit 格式：docs: / feat: / fix: + 中文简述",
        "合并只用 Merge commit，不用 Squash",
        "D5 专门演练了一次真实冲突并留下截图",
    ], size=14, space=12, anchor=MSO_ANCHOR.MIDDLE)

    add_box(s, Inches(6.85), Inches(1.55), Inches(5.75), Inches(3.95), fill=WHITE, line=ACCENT)
    tb = s.shapes.add_textbox(Inches(7.12), Inches(1.72), Inches(5.2), Inches(0.4))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = "AI：写得快，但要人证明它对"
    set_font(r, size=16, bold=True, color=ACCENT)
    bullets(s, Inches(7.12), Inches(2.30), Inches(5.25), Inches(3.7), [
        "3 次代表性交互，每次都有「AI 错在哪 / 我们怎么改」",
        "典型错误：几何管理器混用、进位方向反、边界漏 -128",
        "最值钱的一次 Bug 是对拍发现的，不是 AI 自己发现的",
        "结论：AI 负责写得快，人负责证明它对",
    ], size=14, space=12, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "收尾一句话：AI 省的是打字时间，不是验证责任。")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print("saved", OUT, "slides:", len(prs.slides.__iter__.__self__._sldIdLst))


if __name__ == "__main__":
    build()
