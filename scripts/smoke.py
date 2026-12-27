"""Exercise the native window on an isolated X server using real mouse and keyboard events."""
import ctypes as C
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import time

x = C.CDLL("libX11.so.6")
xt = C.CDLL("libXtst.so.6")
x.XOpenDisplay.restype = C.c_void_p

def settle(seconds=0.16):
    x.XSync(display, False)
    time.sleep(seconds)
    assert app.poll() is None, f"Unexpected exit {app.returncode}"

def key(*names):
    codes = [x.XKeysymToKeycode(display, x.XStringToKeysym(n.encode())) for n in names]
    assert all(codes), names
    for code in codes:
        xt.XTestFakeKeyEvent(display, code, True, 0)
    for code in reversed(codes):
        xt.XTestFakeKeyEvent(display, code, False, 0)
    x.XFlush(display)

def point(px, py):
    xt.XTestFakeMotionEvent(display, 0, px, py, 0)

def click(px, py, end=None):
    point(px, py)
    xt.XTestFakeButtonEvent(display, 1, True, 0)
    if end:
        for i in range(1, 11):
            point(px + (end[0]-px)*i//10, py + (end[1]-py)*i//10)
            settle(0.03)
    xt.XTestFakeButtonEvent(display, 1, False, 0)
    settle()

def capture(name):
    if os.getenv("SMOKE_CAPTURE"):
        sp.run(["import", "-window", "root", str(Path(os.environ["SMOKE_CAPTURE"]) / (name+".png"))], check=True)

def sample(px, py):
    root = x.XDefaultRootWindow(display)
    x.XGetImage.restype = C.c_void_p
    img = C.c_void_p(x.XGetImage(display, root, px, py, 1, 1, -1, 2))
    assert img
    pixel = x.XGetPixel(img, 0, 0) & 0xFFFFFF
    x.XDestroyImage(img)
    return pixel

def expect(px, py, color):
    for _ in range(25):
        if sample(px, py) == color:
            return
        settle(0.08)
    capture("unexpected")
    raise AssertionError(f"({px}, {py}) expected {color:06x}, got {sample(px, py):06x}")

class Attributes(C.Structure):
    # XWindowAttributes up to map_state, plus room for the remaining fields.
    _fields_ = [
        *((k, C.c_int) for k in ("x", "y", "width", "height", "border", "depth")),
        ("visual", C.c_void_p), ("root", C.c_ulong), ("cls", C.c_int),
        ("gravity", C.c_int), ("win_gravity", C.c_int), ("backing", C.c_int),
        ("planes", C.c_ulong), ("pixel", C.c_ulong), ("save", C.c_int),
        ("map", C.c_ulong), ("installed", C.c_int), ("state", C.c_int),
        ("reserved", C.c_long * 16),
    ]

def focus_top(compact=False):
    # An isolated Xvfb has no window manager to focus modal dialogs.
    root = x.XDefaultRootWindow(display)
    window = C.c_ulong()
    count = C.c_uint()
    children = C.POINTER(C.c_ulong)()
    x.XQueryTree(display, root, C.byref(window), C.byref(window), C.byref(children), C.byref(count))
    for i in reversed(range(count.value)):
        w = children[i]
        attrs = Attributes()
        if not x.XGetWindowAttributes(display, w, C.byref(attrs)):
            continue
        if compact and (attrs.width >= 650 or attrs.height >= 300):
            continue
        if attrs.width > 200 and attrs.state == 2:
            x.XSetInputFocus(display, w, 2, 0)
            x.XFree(children)
            settle(0.05)
            return True
    x.XFree(children)
    if compact:
        return False
    raise AssertionError("No focusable GTK window")

def enter_name(filename):
    settle(0.6)
    focus_top()
    capture("save-" + Path(filename).suffix[1:])
    key("Control_L", "a")
    for ch in filename:
        key("period" if ch == "." else ch)
    settle()
    key("Return")
    settle(0.8)

def exercise():
    settle(0.6)
    expect(350, 260, 0xFFFFFF)
    focus_top()
    capture("start")
    click(230,260,(470,260))
    expect(350,260,0x2c75f2)
    capture("stroke")
    key("Control_L","z")
    expect(350,260,0xFFFFFF)
    key("Control_L","Shift_L","z")
    expect(350,260,0x2c75f2)
    click(950,380)
    expect(350,260,0xFFFFFF)
    click(950,380)
    expect(350,260,0x2c75f2)
    # Draw a filled red rectangle using a palette swatch and the U shortcut.
    key("u")
    click(1001, 255)
    click(500, 300, (680, 450))
    expect(580, 350, 0xfc5757)
    # Image > Invert. Undo must leave both the shape and the stroke intact.
    click(163, 19)
    capture("image")
    click(211, 399)
    expect(580, 350, 0x03a8a8)
    key("Control_L", "z")
    expect(580, 350, 0xfc5757)
    capture("shape")
    # Draw the duplicated layer and its thumbnail, then change only the
    # new pixels. Removing both edits should restore the original.
    key("Control_L", "j")
    settle()
    expect(580, 350, 0xfc5757)
    click(163, 19)
    click(211, 399)
    expect(580, 350, 0x03a8a8)
    key("Control_L", "z")
    expect(580, 350, 0xfc5757)
    key("Control_L", "z")
    settle()
    expect(580, 350, 0xfc5757)
    # Try closing before a save. Escape must return to the same canvas.
    key("Control_L", "q")
    settle(0.35)
    focus_top()
    capture("unsaved")
    key("Escape")
    settle(0.35)
    focus_top()
    expect(580, 350, 0xfc5757)
    key("Control_L","s")
    enter_name("smoke.pbleed")
    capture("saved")
    dest = Path(work)/"smoke.pbleed"
    assert dest.exists(), list(Path(work).iterdir())
    assert dest.read_bytes()[:4] == b"PBLD"
    focus_top()
    key("Control_L","q")
    assert app.wait(5) == 0

def check_open():
    settle(0.6)
    focus_top()
    expect(350, 260, 0x2c75f2)
    expect(580, 350, 0xfc5757)
    key("Control_L", "q")
    assert app.wait(5) == 0

def check_install(work):
    # A missing desktop must leave CLI commands available. A launcher
    # symlink must use its real sibling, never a program in the cwd or PATH.
    directory = Path(work) / "missing"
    directory.mkdir()
    program = directory / "photobleed"
    shutil.copy2(exe, program)
    sp.run([program, "--help"], cwd=work, check=True, capture_output=True)
    helper = Path(work) / "photobleed-desktop"
    helper.symlink_to("/bin/true")
    env = dict(os.environ, PATH=work + ":" + os.environ.get("PATH", ""))
    failed = sp.run([program], cwd=work, env=env, capture_output=True, timeout=5)
    assert failed.returncode == 1 and b"Install photobleed-desktop" in failed.stderr, failed
    (directory / "photobleed-desktop").symlink_to(program)
    failed = sp.run([program], cwd=work, env=env, capture_output=True, timeout=5)
    assert failed.returncode == 1 and b"points to the launcher" in failed.stderr, failed
    alias = Path(work) / "alias"
    alias.symlink_to(exe)
    return alias

def reopen():
    settle(0.6)
    focus_top()
    expect(350, 260, 0x2c75f2)
    expect(580, 350, 0xfc5757)
    capture("reopened")
    key("Control_L", "Shift_L", "e")
    enter_name("export.png")
    # Wait until the chooser has actually yielded to the export dialog.
    # A busy GTK image loader can take longer than the initial key delay.
    for _ in range(50):
        if focus_top(compact=True):
            break
        settle(0.1)
    else:
        raise AssertionError("Export confirmation did not appear")
    capture("warning")
    key("Return")
    out = Path(work) / "export.png"
    for _ in range(50):
        settle(0.1)
        if out.exists():
            break
    focus_top()
    assert out.exists(), list(Path(work).iterdir())
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    key("Control_L", "q")
    assert app.wait(5) == 0
    data = sp.check_output([exe, "run", str(out), "--cmd", "document.pixel",
                            "--params", '{"x":314,"y":124}'])
    assert [round(255 * v) for v in json.loads(data)["result"]] == [44, 117, 242, 255]

exe = str(Path("build/photobleed").resolve())
if os.getenv("SMOKE_CAPTURE"):
    Path(os.environ["SMOKE_CAPTURE"]).mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as work:
    os.environ.update(HOME=work, XDG_CONFIG_HOME=work, XDG_CACHE_HOME=work, XDG_DATA_HOME=work, GDK_BACKEND="x11", GSETTINGS_BACKEND="memory", NO_AT_BRIDGE="1")
    server = sp.Popen([os.environ.get("XVFB", "Xvfb"), "-displayfd", "1", "-nolisten", "tcp", "-screen", "0", "1200x800x24"], stdout=sp.PIPE)
    try:
        number = server.stdout.readline().strip()
        assert number.isdigit(), "Xvfb failed to open an isolated display"
        os.environ["DISPLAY"] = ":" + number.decode()
        display = C.c_void_p(x.XOpenDisplay(None))
        assert display
        alias = check_install(work)
        for fn, args in [(exercise, []), (check_open, ["smoke.pbleed"]), (reopen, ["--", "-copy with spaces.pbleed"])]:
            if fn == reopen:
                shutil.copyfile(Path(work) / "smoke.pbleed", Path(work) / args[-1])
            app = sp.Popen([alias, *args], cwd=work)
            try:
                fn()
            finally:
                if app.poll() is None:
                    app.kill()
                    app.wait()
    finally:
        server.terminate()
        server.wait()
print("Desktop smoke passed")
