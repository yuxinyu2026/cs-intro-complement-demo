# -*- coding: utf-8 -*-
"""
tests/capture_result.py
对拍结果归档脚本（纯标准库，不依赖第三方包）。

做两件事：
1. 依次运行 `python tests/verify.py`（8 位全组合）与 `python tests/verify.py 16`（16 位抽样）；
2. 把两次真实控制台输出用 Win32 GDI 绘制到内存位图，再用标准库 zlib/struct
   编码成 images/test_result.png，作为对拍证据入库。

用法：
    python tests/capture_result.py
"""

import os
import subprocess
import sys
import zlib
import struct
import ctypes
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def run_verify(width: str) -> str:
    """运行 verify.py 并返回其标准输出文本。"""
    proc = subprocess.run(
        [sys.executable, os.path.join("tests", "verify.py"), width],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    return proc.stdout.strip()


# ---------------------------------------------------------------- 绘图（GDI）

gdi32 = ctypes.windll.gdi32
user32 = ctypes.windll.user32

BG = (251, 252, 254)
PANEL = (255, 255, 255)
TITLE = (31, 41, 51)
BODY = (33, 37, 41)
MUTED = (107, 119, 133)
GREEN = (24, 128, 56)
BLUE = (47, 111, 237)


def make_font(family: str, size: int, bold: bool = False):
    return gdi32.CreateFontW(
        -size, 0, 0, 0, 700 if bold else 400, 0, 0, 0,
        134, 0, 0, 0, 0, family,
    )


def rgb(c):
    return c[0] | (c[1] << 8) | (c[2] << 16)


def draw_lines(hdc, lines, x, y, line_h, f_body, f_mono, color_map):
    for i, line in enumerate(lines):
        font = f_mono if any(ch in line for ch in "0123456789") else f_body
        gdi32.SelectObject(hdc, font)
        gdi32.SetTextColor(hdc, rgb(color_map.get(i, BODY)))
        gdi32.TextOutW(hdc, x, y + i * line_h, line, len(line))


# ---------------------------------------------------------------- PNG 编码

def write_png(path: str, width: int, height: int, pixels: bytes):
    """pixels: 长度 width*height*4 的 BGRA 缓冲，转成 RGB 后写 PNG。"""
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # filter type 0
        row = pixels[y * stride:(y + 1) * stride]
        for x in range(width):
            b, g, r = row[x * 4], row[x * 4 + 1], row[x * 4 + 2]
            raw += bytes((r, g, b))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main() -> int:
    out8 = run_verify("8")
    out16 = run_verify("16")
    lines8, lines16 = out8.splitlines(), out16.splitlines()

    W, H = 1080, 600
    line_h = 30
    pad = 40

    screen = user32.GetDC(0)
    mem_dc = gdi32.CreateCompatibleDC(screen)
    bmp = gdi32.CreateCompatibleBitmap(screen, W, H)
    gdi32.SelectObject(mem_dc, bmp)

    brush_bg = gdi32.CreateSolidBrush(rgb(BG))
    user32.FillRect(mem_dc, ctypes.byref(wintypes.RECT(0, 0, W, H)), brush_bg)

    f_title = make_font("Microsoft YaHei UI", 24, True)
    f_sub = make_font("Microsoft YaHei UI", 14, False)
    f_body = make_font("Microsoft YaHei UI", 17, False)
    f_mono = make_font("Consolas", 17, False)
    f_tag = make_font("Microsoft YaHei UI", 15, True)

    title_text = "补码引擎对拍结果（tests/verify.py）"
    sub_text = "core/bitops.py 与 Python 内建整数运算逐项比对；绿色 ✅ 表示全部一致。"
    gdi32.SelectObject(mem_dc, f_title)
    gdi32.SetTextColor(mem_dc, rgb(TITLE))
    gdi32.TextOutW(mem_dc, pad, 28, title_text, len(title_text))
    gdi32.SelectObject(mem_dc, f_sub)
    gdi32.SetTextColor(mem_dc, rgb(MUTED))
    gdi32.TextOutW(mem_dc, pad, 70, sub_text, len(sub_text))

    panels = [("① 8 位全组合：python tests/verify.py", lines8, 110),
              ("② 16 位抽样：python tests/verify.py 16", lines16, 320)]

    for title, lines, py in panels:
        rc = wintypes.RECT(pad, py, W - pad, py + 180)
        user32.FillRect(mem_dc, ctypes.byref(rc), gdi32.CreateSolidBrush(rgb(PANEL)))
        gdi32.SelectObject(mem_dc, f_tag)
        gdi32.SetTextColor(mem_dc, rgb(BLUE))
        gdi32.TextOutW(mem_dc, pad + 16, py + 14, title, len(title))

        color_map = {}
        for i, ln in enumerate(lines):
            if "全部一致" in ln:
                color_map[i] = GREEN
            elif ln.startswith("==="):
                color_map[i] = TITLE
            elif ln.startswith("结论"):
                color_map[i] = MUTED
        draw_lines(mem_dc, lines, pad + 16, py + 50, line_h, f_body, f_mono, color_map)

    # 读取像素
    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                    ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                    ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                    ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                    ("biClrImportant", ctypes.c_uint32)]

    bi = BITMAPINFOHEADER()
    bi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.biWidth = W
    bi.biHeight = -H
    bi.biPlanes = 1
    bi.biBitCount = 32
    bi.biCompression = 0
    buf = ctypes.create_string_buffer(W * H * 4)
    gdi32.GetDIBits(mem_dc, bmp, 0, H, buf, ctypes.byref(bi), 0)

    out_path = os.path.join(ROOT, "images", "test_result.png")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    write_png(out_path, W, H, buf.raw)

    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem_dc)
    user32.ReleaseDC(0, screen)

    print("已保存对拍截图:", out_path)
    print(out8)
    print(out16)
    return 0


if __name__ == "__main__":
    sys.exit(main())
