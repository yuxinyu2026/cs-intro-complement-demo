# -*- coding: utf-8 -*-
"""tools/shoot_ui.py —— 为 UI 岗生成真实运行截图（纯标准库，不需要 Pillow / numpy）。

实现方式：取窗口客户区在屏幕上的位置 -> 从桌面 DC BitBlt 到内存位图 -> 用 zlib 手写 PNG。
截图前把窗口临时置顶，保证画面里没有别的窗口；截图尺寸就是窗口客户区 1250×760。

生成（相对仓库根目录）：
    images/main_ui.png               主界面：-5 + 3，8 位，展开到末步
    images/invalid_input.png         非法输入提示：abc + 红色错误提示 + 弹窗
    images/main_ui_16bit.png         16 位模式：-300 + 258
    images/width16.png               同上（ui/README 约定的文件名）
    images/main_ui_overflow.png      溢出：100 + 100（README 在用）
    images/twos_complement_steps.png 单步：第 2 步，展示 -5 的求补

用法：
    python tools/shoot_ui.py
"""

from __future__ import annotations

import ctypes
import os
import shutil
import struct
import sys
import time
import zlib
from ctypes import wintypes

if sys.platform != "win32":
    print("该脚本依赖 Win32 GDI 截图，仅支持 Windows。")
    sys.exit(1)

# 截图前声明 DPI 感知，并把 Tk 的缩放固定回 100% 基准（1.3333 像素/磅）。
# 本机是 125% 缩放：不声明感知的话，Windows 会把 1250×760 的窗口放大成 1565×990 的位图，
# 截图尺寸就和 README 约定的 1250×760 对不上；声明感知后窗口按物理像素渲染，图片清晰且尺寸准确。
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:                                 # 老系统没有 shcore.dll
    ctypes.windll.user32.SetProcessDPIAware()

import tkinter as tk  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import main as app_main  # noqa: E402

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

SRCCOPY = 0x00CC0020
PW_CLIENTONLY = 0x00000001
PW_RENDERFULLCONTENT = 0x00000002
WM_CLOSE = 0x0010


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
    _fields_ = [("bmiHeader", BITMAPINFOHEADER),
                ("bmiColors", wintypes.DWORD * 3)]


# ---------------------------------------------------------------- PNG 编码

def write_png(path: str, width: int, height: int, bgra: bytes) -> None:
    """bgra: 长度 width*height*4 的 BGRA 缓冲；转 RGB 后写 PNG。"""
    def chunk(tag: bytes, data: bytes) -> bytes:
        body = struct.pack(">I", len(data)) + tag + data
        return body + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        row = bgra[y * stride:(y + 1) * stride]
        raw.append(0)                      # 每行 filter type 0
        rgb = bytearray(width * 3)
        rgb[0::3] = row[2::4]
        rgb[1::3] = row[1::4]
        rgb[2::3] = row[0::4]
        raw += rgb

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------- 截图

def client_rect(hwnd: int) -> tuple[int, int, int, int]:
    """客户区在屏幕上的位置与大小：截图只截 1250×760 的窗口内容，不带标题栏和边框。"""
    rect = wintypes.RECT()
    user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect))
    point = wintypes.POINT(0, 0)
    user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(point))
    return point.x, point.y, rect.right, rect.bottom


def capture(hwnd: int, path: str, overlay_hwnd: int | None = None) -> None:
    """把窗口客户区当前画面抓成 PNG（精确 1250×760，优先 PrintWindow 防黑屏/遮挡）。"""
    left, top, width, height = client_rect(hwnd)
    if width <= 0 or height <= 0:
        raise RuntimeError(f"窗口尺寸异常：{width}x{height}")

    screen_dc = user32.GetDC(0)
    mem_dc = gdi32.CreateCompatibleDC(screen_dc)
    bmp = gdi32.CreateCompatibleBitmap(screen_dc, width, height)
    old = gdi32.SelectObject(mem_dc, bmp)
    try:
        ok = user32.PrintWindow(wintypes.HWND(hwnd), mem_dc, PW_CLIENTONLY | PW_RENDERFULLCONTENT)
        if not ok:
            gdi32.BitBlt(mem_dc, 0, 0, width, height,
                         screen_dc, left, top, SRCCOPY)

        # 若有子弹窗（如 messagebox），一并用 PrintWindow 合成到对应位置
        if overlay_hwnd:
            dlg_rect = wintypes.RECT()
            if user32.GetWindowRect(wintypes.HWND(overlay_hwnd), ctypes.byref(dlg_rect)):
                dw = dlg_rect.right - dlg_rect.left
                dh = dlg_rect.bottom - dlg_rect.top
                if dw > 0 and dh > 0:
                    dlg_dc = gdi32.CreateCompatibleDC(screen_dc)
                    dlg_bmp = gdi32.CreateCompatibleBitmap(screen_dc, dw, dh)
                    dlg_old = gdi32.SelectObject(dlg_dc, dlg_bmp)
                    try:
                        if user32.PrintWindow(wintypes.HWND(overlay_hwnd), dlg_dc, PW_RENDERFULLCONTENT):
                            # 裁掉 Win10/11 原生对话框外圈 8px 透明阴影（PrintWindow 下呈黑色）
                            trim_l, trim_t, trim_r, trim_b = 8, 1, 8, 8
                            cw_d = max(1, dw - trim_l - trim_r)
                            ch_d = max(1, dh - trim_t - trim_b)
                            dx = max(0, (width - cw_d) // 2)
                            dy = max(0, (height - ch_d) // 2)
                            gdi32.BitBlt(mem_dc, dx, dy, cw_d, ch_d, dlg_dc, trim_l, trim_t, SRCCOPY)
                    finally:
                        gdi32.SelectObject(dlg_dc, dlg_old)
                        gdi32.DeleteObject(dlg_bmp)
                        gdi32.DeleteDC(dlg_dc)

        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height        # 负值 = 自上而下
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0         # BI_RGB

        buf = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(mem_dc, bmp, 0, height, buf, ctypes.byref(bmi), 0)
        write_png(path, width, height, buf.raw)
    finally:
        gdi32.SelectObject(mem_dc, old)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(0, screen_dc)

    print(f"saved {os.path.basename(path):32s} {width}x{height}")


def find_dialog() -> int | None:
    """找本进程里可见的 #32770（messagebox）窗口。"""
    found = []
    proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd, _lparam):
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value != os.getpid() or not user32.IsWindowVisible(hwnd):
            return True
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, name, 64)
        if name.value == "#32770":
            found.append(hwnd)
        return True

    user32.EnumWindows(proc(callback), 0)
    return found[0] if found else None


# ---------------------------------------------------------------- 主流程

def snap(root: tk.Tk, path: str, settle: float = 0.35) -> None:
    root.update_idletasks()
    root.update()
    time.sleep(settle)
    capture(int(root.wm_frame(), 16), path)


def main() -> int:
    out_dir = os.path.join(ROOT, "images")
    os.makedirs(out_dir, exist_ok=True)

    root = tk.Tk()
    root.tk.call("tk", "scaling", 1.3333)   # 固定 100% 基准，窗口 = 1250×760 物理像素
    app = app_main.ComplementApp(root)
    root.attributes("-topmost", True)       # 保证截图时窗口在最前
    root.update()
    print(f"dpi={user32.GetDpiForWindow(wintypes.HWND(int(root.wm_frame(), 16)))} "
          f"tk_scaling={root.tk.call('tk', 'scaling'):.4f} "
          f"window={root.winfo_width()}x{root.winfo_height()}")

    def set_inputs(a, b, width):
        for entry, value in ((app.entry_a, a), (app.entry_b, b)):
            entry.delete(0, tk.END)
            entry.insert(0, str(value))
        app.width_var.set(str(width))
        app.calculate()

    # 1) 主界面：-5 + 3，8 位，展开到末步
    set_inputs(-5, 3, 8)
    app.show_all()
    snap(root, os.path.join(out_dir, "main_ui.png"))

    # 2) 16 位模式：-300 + 258
    set_inputs(-300, 258, 16)
    app.show_all()
    snap(root, os.path.join(out_dir, "main_ui_16bit.png"))
    shutil.copyfile(os.path.join(out_dir, "main_ui_16bit.png"),
                    os.path.join(out_dir, "width16.png"))

    # 3) 溢出：100 + 100
    set_inputs(100, 100, 8)
    app.show_all()
    snap(root, os.path.join(out_dir, "main_ui_overflow.png"))

    # 4) 求补过程：第 2 步
    set_inputs(-5, 3, 8)
    app.next_step()
    snap(root, os.path.join(out_dir, "twos_complement_steps.png"))

    # 5) 非法输入：先回到 -5 + 3 的完整结果，再把 a 改成 abc -> 红框 + 红字 + 原生弹窗
    set_inputs(-5, 3, 8)
    app.show_all()
    app.entry_a.delete(0, tk.END)
    app.entry_a.insert(0, "abc")
    app.entry_b.delete(0, tk.END)
    app.entry_b.insert(0, "3")
    app.width_var.set("8")
    app.ui.clear_error()

    def shoot_dialog() -> None:
        time.sleep(0.4)                     # 等原生弹窗画完
        dialog = find_dialog()
        capture(int(root.wm_frame(), 16),
                os.path.join(out_dir, "invalid_input.png"),
                overlay_hwnd=dialog)
        if dialog:
            user32.PostMessageW(wintypes.HWND(dialog), WM_CLOSE, 0, 0)

    root.after(700, shoot_dialog)
    app.calculate()                         # 阻塞在 messagebox，shoot_dialog 里关闭

    root.update()
    root.destroy()
    return 0


if __name__ == "__main__":
    sys.exit(main())
