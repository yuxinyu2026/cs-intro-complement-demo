# -*- coding: utf-8 -*-
"""生成真实运行截图，用于设计文档与 PPT。

不用屏幕坐标抓图（会被 DPI 缩放和窗口偏移搞乱），
改用 Win32 PrintWindow 直接把窗口渲染到位图。

运行： python tools/shoot.py <输出目录>
"""
import ctypes
import os
import sys
import time
import tkinter as tk
from ctypes import wintypes

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import main as app_main  # noqa: E402

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def trim_black_border(img, threshold=18, max_trim=40):
    """PrintWindow 会在窗口阴影区留黑边，按行/列平均亮度自动裁掉。"""
    import numpy as np

    a = np.asarray(img.convert("L"), dtype=np.float32)
    top, bottom, left, right = 0, a.shape[0], 0, a.shape[1]

    while top < max_trim and a[top, :].mean() < threshold:
        top += 1
    while (a.shape[0] - bottom) < max_trim and a[bottom - 1, :].mean() < threshold:
        bottom -= 1
    while left < max_trim and a[:, left].mean() < threshold:
        left += 1
    while (a.shape[1] - right) < max_trim and a[:, right - 1].mean() < threshold:
        right -= 1
    if bottom - top > 100 and right - left > 100:
        return img.crop((left, top, right, bottom))
    return img


def grab_hwnd(hwnd, path):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w <= 0 or h <= 0:
        raise RuntimeError(f"bad window size {w}x{h}")

    hwnd_dc = user32.GetWindowDC(hwnd)
    mfc_dc = gdi32.CreateCompatibleDC(hwnd_dc)
    bmp = gdi32.CreateCompatibleBitmap(hwnd_dc, w, h)
    gdi32.SelectObject(mfc_dc, bmp)
    user32.PrintWindow(hwnd, mfc_dc, 2)          # PW_RENDERFULLCONTENT

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h                 # 负值 = 自上而下
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0             # BI_RGB

    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mfc_dc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")
    img = trim_black_border(img)
    img.save(path)

    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mfc_dc)
    user32.ReleaseDC(hwnd, hwnd_dc)
    print(f"saved {os.path.basename(path):32s} {img.size[0]}x{img.size[1]}")
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "images")
    os.makedirs(out, exist_ok=True)

    root = tk.Tk()
    app = app_main.ComplementApp(root)
    root.update()

    hwnd = int(root.wm_frame(), 16)

    def shot(name):
        root.update_idletasks()
        root.update()
        time.sleep(0.5)
        grab_hwnd(hwnd, os.path.join(out, name))

    def set_inputs(a, b, width):
        app.entry_a.delete(0, tk.END)
        app.entry_a.insert(0, str(a))
        app.entry_b.delete(0, tk.END)
        app.entry_b.insert(0, str(b))
        app.width_var.set(str(width))
        app.calculate()

    set_inputs(-5, 3, 8); app.show_all()
    shot("main_ui.png")

    set_inputs(100, 100, 8); app.show_all()
    shot("main_ui_overflow.png")

    set_inputs(-300, 258, 16); app.show_all()
    shot("main_ui_16bit.png")

    set_inputs(-5, 3, 8); app.next_step()
    shot("twos_complement_steps.png")

    root.destroy()


if __name__ == "__main__":
    main()
