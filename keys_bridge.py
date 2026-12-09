# -*- coding: utf-8 -*-
"""
横移压枪 · 游戏内按键桥接 (keys_bridge)
------------------------------------------------------
作用：Apex 全屏（或任何窗口获得焦点）时，网页收不到 A/D 键。
     这个小程序用 Windows 低级键盘钩子做全局监听，把 A/D 的按下时刻
     通过本地 HTTP 推给网页，网页就能在悬浮窗里给音游式判定反馈了。

只依赖 Python 标准库；只监听 A / D 两个键；不上传任何数据。
按 Ctrl+C（或关闭窗口）退出。
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import threading
import time
from collections import deque
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = 8765
VERSION = "1.0"

user32 = ctypes.WinDLL("user32", use_last_error=True)

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

VK_NAMES = {0x41: "L", 0x44: "R"}   # A -> 左  D -> 右
HOTKEYS = {0x77: "F8"}              # F8 -> 开始/停止（游戏里也能按）

# ---------------------------------------------------------------- 事件缓冲
_lock = threading.Condition()
_seq = 0
_events = deque(maxlen=800)
_armed = False
_pressed = set()


def emit(dir_name, down, flags):
    """把一次按键事件放进缓冲，唤醒所有 SSE 客户端。"""
    global _seq
    with _lock:
        if not _armed:
            return
        _seq += 1
        _events.append({
            "type": "key",
            "dir": dir_name,
            "down": 1 if down else 0,
            "t": time.perf_counter() * 1000.0,   # QPC 毫秒，和浏览器 performance.now 同一时基
            "seq": _seq,
            "injected": bool(flags & 0x10),
        })
        _lock.notify_all()


def emit_hotkey(key):
    """热键不受 arm 限制，随时可用。"""
    global _seq
    with _lock:
        _seq += 1
        _events.append({
            "type": "hotkey",
            "key": key,
            "down": 1,
            "t": time.perf_counter() * 1000.0,
            "seq": _seq,
        })
        _lock.notify_all()
    print(f"[hotkey] {key}")


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wt.DWORD),
        ("scanCode", wt.DWORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


# ---------------------------------------------------------------- 窗口置顶
HWND_TOPMOST = ctypes.c_void_p(-1)
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010

user32.SetWindowPos.argtypes = [
    wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint
]
user32.SetWindowPos.restype = wt.BOOL


def find_window(substr):
    """按标题子串找可见顶层窗口。"""
    found = []
    cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if substr in buf.value:
                found.append(hwnd)
        return True

    user32.EnumWindows(cb_type(cb), 0)
    return found[0] if found else None


def pin_topmost(hwnd):
    return bool(user32.SetWindowPos(
        hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
    ))


HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t)

# 64 位下 LPARAM 是 LONG_PTR：必须按指针宽度声明，否则指针会被截断、CallNextHookEx 溢出
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t]
user32.CallNextHookEx.restype = ctypes.c_ssize_t


def _hook_proc(nCode, wParam, lParam):
    if nCode == 0 and wParam in (WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP):
        kb = ctypes.cast(ctypes.c_void_p(lParam), ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
        name = VK_NAMES.get(kb.vkCode)
        hot = HOTKEYS.get(kb.vkCode)
        if name or hot:
            down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
            if down:
                if kb.vkCode in _pressed:      # 过滤按住产生的自动重复
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)
                _pressed.add(kb.vkCode)
            else:
                _pressed.discard(kb.vkCode)
            if hot:
                if down:
                    emit_hotkey(hot)
            else:
                emit(name, down, kb.flags)
    return user32.CallNextHookEx(None, nCode, wParam, lParam)


_hook_cb = HOOKPROC(_hook_proc)
_hook_ready = threading.Event()
_hook_info = {}


def hook_thread():
    """低级键盘钩子必须和它的消息循环在同一个线程里。"""
    h = user32.SetWindowsHookExW(WH_KEYBOARD_LL, _hook_cb, 0, 0)
    _hook_info["handle"] = h
    _hook_info["error"] = ctypes.get_last_error()
    _hook_ready.set()
    msg = wt.MSG()
    while user32.GetMessageW(ctypes.byref(msg), 0, 0, 0) > 0:
        pass


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # 安静模式：不刷访问日志

    # ---- 工具 ----
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        # 网页如果部署在公网 https，Chrome 的 Private Network Access 会要求这个头
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Cache-Control", "no-store")

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _query(self):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path)
        return u.path, parse_qs(u.query)

    # ---- 路由 ----
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        global _armed
        path, q = self._query()
        try:
            if path == "/ping":
                self._json({"ok": 1, "version": VERSION, "port": PORT})
            elif path == "/clock":
                self._json({"qpc": time.perf_counter() * 1000.0, "unix": time.time() * 1000.0})
            elif path == "/status":
                with _lock:
                    self._json({"armed": _armed, "seq": _seq})
            elif path == "/arm":
                on = q.get("on", ["1"])[0] not in ("0", "", "false")
                with _lock:
                    _armed = on
                    if on:
                        _events.clear()
                print(f"[arm] 判定按钮 {'开启' if on else '关闭'}")
                self._json({"armed": _armed})
            elif path == "/debug/key" and os.environ.get("RST_DEBUG"):
                emit(q.get("dir", ["L"])[0], True, 0)
                self._json({"ok": 1})
            elif path == "/topmost":
                sub = q.get("match", ["横移压枪"])[0]
                hwnd = find_window(sub)
                if hwnd:
                    ok = pin_topmost(hwnd)
                    print(f"[topmost] {'置顶' if ok else '置顶失败'} hwnd={hwnd}")
                    self._json({"ok": 1 if ok else 0, "hwnd": int(hwnd)})
                else:
                    self._json({"ok": 0, "error": "window not found"}, 404)
            elif path == "/sse":
                self._sse()
            elif path == "/quit":
                self._json({"ok": 1})
                threading.Thread(target=shutdown, daemon=True).start()
            else:
                self._json({"ok": 0, "error": "not found"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # ---- SSE ----
    def _sse(self):
        with _lock:
            cursor = _seq
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.wfile.write(b": connected\n\n")
        self.wfile.flush()
        print("[link] 网页已连接")
        last_ping = time.time()
        while True:
            with _lock:
                _lock.wait(timeout=0.4)
                new = [e for e in list(_events) if e["seq"] > cursor]
                if new:
                    cursor = new[-1]["seq"]
            if new:
                for e in new:
                    try:
                        self.wfile.write(("data: " + json.dumps(e) + "\n\n").encode("utf-8"))
                    except (BrokenPipeError, ConnectionResetError):
                        return
                try:
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    return
            now = time.time()
            if now - last_ping > 5:
                last_ping = now
                try:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    return


def shutdown():
    os._exit(0)


# ---------------------------------------------------------------- main
def main():
    print("=" * 58)
    print("  横移压枪 · 游戏内按键桥接  v" + VERSION)
    print("  监听 A / D（全局，不需要 Apex 窗口聚焦）")
    print("  地址: http://127.0.0.1:%d" % PORT)
    print("  保持本窗口开着；网页里点开始后会自动开启判定。")
    print("=" * 58)

    t = threading.Thread(target=hook_thread, daemon=True)
    t.start()
    _hook_ready.wait(2.0)
    if not _hook_info.get("handle"):
        print("!! 键盘钩子安装失败, 错误码:", _hook_info.get("error"))
        print("!! 如果被杀软拦截, 请把本文件加入信任。")
        if sys.stdin and sys.stdin.isatty():
            input("按回车退出...")
        return

    print("[ok] 全局键盘钩子已安装, 等待网页连接...")

    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    srv.daemon_threads = True
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        print("\n[bye] 已退出")


if __name__ == "__main__":
    main()
