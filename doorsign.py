#!/usr/bin/env python3
"""Door Sign: animated signs for 64x16 iPixel Color LED strips.

    python3 doorsign.py                    open the web page (the first run sets everything up)
    python3 doorsign.py setup [ADDRESS]    find your strip and remember it
    python3 doorsign.py list               sign names
    python3 doorsign.py show NAME          put a sign on the strip (part of a name is enough: show meeting)
    python3 doorsign.py off                turn the strip off
    python3 doorsign.py dim 40             brightness, 0 to 100
    python3 doorsign.py rotate on|off      on = the strip hangs upside down, so signs are sent turned around
    python3 doorsign.py reset              erase what is saved on the strip (when it is stuck on something else)
    python3 doorsign.py make [NAME ...]    redraw the signs in make_signs.py and my_signs.py
    python3 doorsign.py import FILE [NAME] turn any GIF or picture into a sign
    python3 doorsign.py sheet NAME         lay a sign's frames out in one PNG, to check an animation
    python3 doorsign.py check              self-test; needs no strip
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

if __name__ == "__main__" and Path(sys.prefix).resolve() != VENV.resolve():
    # Not running inside our own environment yet: build it on the first run, then start again inside it.
    try:
        if not PY.exists():
            if sys.version_info < (3, 10):
                newer = [p for p in (shutil.which("python3.%d" % v) for v in (13, 12, 11, 10)) if p]
                if not newer:
                    sys.exit("Door Sign needs Python 3.10 or newer. Get it from python.org "
                             "(on a Mac with Homebrew: brew install python@3.12), then run this again.")
                sys.exit(subprocess.call([newer[0], __file__] + sys.argv[1:]))
            print("First run: installing what Door Sign needs into .venv (about a minute)...", flush=True)
            subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
            subprocess.check_call([str(PY), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                                   "-r", str(ROOT / "requirements.txt")])
        sys.exit(subprocess.call([str(PY), __file__] + sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)

import io
import re
import tempfile
import threading
import time
import webbrowser
from functools import lru_cache

from PIL import Image, ImageDraw

W, H, MS = 64, 16, 100                  # the strip's size in pixels, and milliseconds per frame
MAX_FRAMES = 600                        # one minute
SIGN_DIR, BUILD, CONFIG = ROOT / "signs", ROOT / ".build", ROOT / "config.json"
HELPER = Path.home() / "Applications" / "Door Sign.app"


class Problem(Exception):
    """Something the person can fix. The message is shown to them as it is."""


def config(**changes):
    """config.json as a dict. Keyword arguments are written back first; None removes a key."""
    cfg = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    if changes:
        cfg.update(changes)
        cfg = {k: v for k, v in cfg.items() if v is not None}
        CONFIG.write_text(json.dumps(cfg, indent=2) + "\n")
    return cfg


# ---------- pictures ----------
def local_colour_tables(gif):
    """How many frames of a GIF carry their own colour table. Must be 0 - see save()."""
    pos, n = 13 + (3 << (gif[10] & 7) + 1 if gif[10] & 0x80 else 0), 0
    while gif[pos] != 0x3B:                                               # until the trailer
        if gif[pos] == 0x2C:                                              # a frame
            flags = gif[pos + 9]
            n += flags >> 7
            pos += 11 + (3 << (flags & 7) + 1 if flags & 0x80 else 0)
        else:                                                             # an extension block
            pos += 2
        while gif[pos]:                                                   # skip the data that follows either
            pos += gif[pos] + 1
        pos += 1
    return n


def save(path, frames, scale=1):
    """Write a GIF with ONE colour table for the whole animation and full frames.
    The strip ignores per-frame colour tables: it drew every frame with the first frame's colours, so anything not
    in frame 1 came out the wrong colour or invisible. Pillow only leaves them out if given a palette."""
    colours = sorted({c for im in frames for _, c in im.getcolors(W * H)})   # black sorts first
    assert len(colours) <= 256, f"{path.name}: {len(colours)} colours, a GIF holds 256"
    flat = bytes(v for c in colours for v in c)
    index = {bytes(c): i for i, c in enumerate(colours)}
    ims = []
    for im in frames:                                                     # exact lookup; Pillow's own quantize() merges near-identical shades
        raw = im.tobytes()
        p = Image.frombytes("P", im.size, bytes(index[raw[i:i + 3]] for i in range(0, len(raw), 3)))
        p.putpalette(flat)
        ims.append(p.resize((W * scale, H * scale), Image.NEAREST))
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=MS, loop=0, disposal=2, palette=flat)
    # The check: no per-frame tables, and playing the file back gives exactly the frames we drew, for as long.
    assert local_colour_tables(path.read_bytes()) == 0, path.name
    gif, k = Image.open(path), 0
    for i in range(gif.n_frames):
        gif.seek(i)
        want = frames[k].resize(gif.size, Image.NEAREST)
        assert gif.convert("RGB").tobytes() == want.tobytes(), f"{path.name}: frame {i} came back different"
        k += gif.info["duration"] // MS
    assert k == len(frames), path.name
    return gif.n_frames, len(colours)


def fit(im):
    """Any picture -> one 64x16 frame: see-through parts turn black, the rest is scaled to fit and centred."""
    im = im.convert("RGBA")
    flat = Image.new("RGB", im.size)
    flat.paste(im, mask=im.getchannel("A"))
    if flat.size == (W, H):
        return flat
    k = min(W / flat.width, H / flat.height)
    size = max(1, round(flat.width * k)), max(1, round(flat.height * k))
    whole = flat.width % size[0] == 0 and flat.height % size[1] == 0      # enlarged pixel art shrinks back exactly
    out = Image.new("RGB", (W, H))
    out.paste(flat.resize(size, Image.NEAREST if whole else Image.LANCZOS), ((W - size[0]) // 2, (H - size[1]) // 2))
    return out


def load(src):
    """Any picture or GIF (a path or an open file) -> a list of 64x16 frames, one per 100 ms."""
    try:
        im, frames = Image.open(src), []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            frames += [fit(im)] * max(1, round(im.info.get("duration", MS) / MS))
            if len(frames) > MAX_FRAMES:
                raise Problem(f"That animation is longer than {MAX_FRAMES * MS // 1000} seconds. Trim it first.")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise Problem("That file is not a picture I can read. Try a GIF or a PNG.")
    return frames


def limit_colours(frames):
    """A GIF holds 256 colours and the strip wants one table for the whole animation, so pick them across all frames."""
    if len({c for f in frames for _, c in f.getcolors(W * H)}) <= 256:
        return frames
    reel = Image.new("RGB", (W, H * len(frames)))
    for i, f in enumerate(frames):
        reel.paste(f, (0, i * H))
    reel = reel.quantize(256, dither=Image.Dither.NONE).convert("RGB")
    return [reel.crop((0, i * H, W, i * H + H)) for i in range(len(frames))]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "sign"


def names():
    """Sign names: the ones listed under "order" in config.json first, then the rest alphabetically."""
    first = config().get("order", [])
    return sorted(sorted(p.stem for p in SIGN_DIR.glob("*.gif")), key=lambda n: first.index(n) if n in first else len(first))


def match(wanted):
    """Part of a name is enough: 'meeting' finds in_a_meeting."""
    hit = [n for n in names() if n == wanted] or [n for n in names() if wanted and wanted in n]
    if not hit:
        raise Problem(f"No sign called '{wanted}'. Signs: {', '.join(names()) or 'none yet'}")
    return hit[0]


def add_sign(src, name=""):
    """Turn any picture or GIF (a path, or the file's bytes) into signs/<name>.gif. Returns the name."""
    data = isinstance(src, bytes)
    frames = limit_colours(load(io.BytesIO(src) if data else src))
    name = slug(name or ("my_sign" if data else Path(src).stem))
    SIGN_DIR.mkdir(exist_ok=True)
    save(SIGN_DIR / f"{name}.gif", frames)
    return name


def sheet(wanted, cols=8, scale=4):
    """Lay a sign's frames out in one PNG (at most 64, evenly spaced, each labelled with its number and time)."""
    name = match(wanted)
    frames = load(SIGN_DIR / f"{name}.gif")
    picks = range(0, len(frames), -(-len(frames) // 64))
    cw, ch = W * scale + 6, H * scale + 16
    im = Image.new("RGB", (cols * cw + 6, -(-len(picks) // cols) * ch + 6), (45, 45, 50))
    draw = ImageDraw.Draw(im)
    for n, i in enumerate(picks):
        x, y = 6 + n % cols * cw, 6 + n // cols * ch
        draw.text((x, y), f"{i}  {i * MS / 1000:.1f}s", fill=(200, 200, 200))
        im.paste(frames[i].resize((W * scale, H * scale), Image.NEAREST), (x, y + 11))
    BUILD.mkdir(exist_ok=True)
    out = BUILD / f"{name}_sheet.png"
    im.save(out)
    return out


# ---------- the strip ----------
# pypixelcolor re-encodes every GIF and gives each frame its own colour table, which this strip cannot show (see
# save()). RAW makes it send our bytes untouched. It reaches into a private function, so requirements.txt pins the version.
RAW = """import sys, pypixelcolor.cli, pypixelcolor.commands.send_image
sys.modules["pypixelcolor.commands.send_image"]._resize_image = lambda data, *a, **k: data
pypixelcolor.cli.main()"""
SCAN = ("import json; from pypixelcolor.scanner import scan_devices_sync as scan; "
        "print(json.dumps([[d.name, d.address] for d in scan(8)]))")
UNREACHABLE = ("Could not reach the strip. Check that it is powered on and nearby, and that the iPixel Color app "
               "is fully closed on every phone (only one device can connect at a time).")


def strip(*commands):
    """Run pypixelcolor commands on the strip: strip(["set_power", "on"], ["send_image", path, "save_slot=1"])."""
    address = config().get("strip")
    if not address:
        raise Problem("No strip chosen yet. Run: python3 doorsign.py setup")
    args = [sys.executable, "-c", RAW, "-a", address, "-l", "WARNING"]
    for c in commands:
        args += ["-c"] + [str(x) for x in c]
    said = ""
    for attempt in range(2):                # uploads occasionally drop the Bluetooth link; one retry has been enough
        if attempt:
            time.sleep(3)
        try:
            p = subprocess.run(args, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            said = "It took too long."
            continue
        if p.returncode == 0:
            return
        said = (p.stdout + p.stderr).strip()
    raise Problem(UNREACHABLE + "\n" + said[-300:])


def show(wanted):
    """Upload a sign. Every switch uploads afresh: asking the strip to replay a saved slot is acknowledged
    but does not change what it shows."""
    name = match(wanted)
    src = SIGN_DIR / f"{name}.gif"
    if config().get("rotate"):              # strip hangs upside down: send a turned copy, the original stays upright
        BUILD.mkdir(exist_ok=True)
        src = BUILD / f"{name}.gif"
        save(src, [f.rotate(180) for f in load(SIGN_DIR / f"{name}.gif")])
    strip(["set_power", "on"], ["send_image", src, "save_slot=1"])           # slot 1 always holds the current sign
    config(current=name)
    return name


def reset():
    """Erase every saved slot, then put the current sign back. For a strip that keeps showing what a phone left on it."""
    strip(*[["delete", n] for n in range(256)])
    if config().get("current") in names():
        show(config()["current"])


def scan():
    """LED devices in Bluetooth range, likeliest first: [{"name": ..., "address": ...}]."""
    p = subprocess.run([sys.executable, "-c", SCAN], capture_output=True, text=True, timeout=90)
    if p.returncode:
        raise Problem("The Bluetooth scan did not run. Check that Bluetooth is on and that this program is allowed "
                      "to use it.\n" + p.stderr.strip()[-300:])
    found = [{"name": n, "address": a} for n, a in json.loads(p.stdout.strip().splitlines()[-1])]
    return sorted(found, key=lambda d: not d["name"].startswith("LED_BLE"))


def setup(address=None):
    found = scan()
    for d in found:
        print(f"  {d['name']}  {d['address']}")
    pick = [d for d in found if (d["address"] == address if address else d["name"].startswith("LED_BLE"))]
    if address and not pick:
        pick = [{"name": "", "address": address}]
    if not pick:
        raise Problem("No strip found. Power it on, bring it close, fully close the iPixel Color phone app, then try again.")
    if len(pick) > 1:
        raise Problem("More than one strip is nearby. Choose yours with: python3 doorsign.py setup ADDRESS")
    config(strip=pick[0]["address"], strip_name=pick[0]["name"])


def install_helper():
    if sys.platform != "darwin":
        raise Problem("The menu bar helper is for Macs.")
    p = subprocess.run(["/bin/zsh", str(ROOT / "mac" / "build_app.sh")], capture_output=True, text=True, timeout=300)
    if p.returncode:
        raise Problem("The helper did not build. It needs Apple's command line tools: run  xcode-select --install  "
                      "in Terminal, then try again.\n" + (p.stdout + p.stderr).strip()[-300:])
    subprocess.run(["open", str(HELPER)])


# ---------- the web page ----------
@lru_cache(maxsize=None)
def _sign_info(name, stamp):
    with Image.open(SIGN_DIR / f"{name}.gif") as im:
        ms = 0
        for i in range(im.n_frames):
            im.seek(i)
            ms += im.info.get("duration", MS)
    return {"name": name, "seconds": round(ms / 1000, 1), "v": stamp}


def state():
    cfg = config()
    return {"strip": cfg.get("strip"), "strip_name": cfg.get("strip_name"), "rotate": bool(cfg.get("rotate")),
            "current": cfg.get("current"), "mac": sys.platform == "darwin", "helper": HELPER.exists(),
            "signs": [_sign_info(n, (SIGN_DIR / f"{n}.gif").stat().st_mtime_ns) for n in names()]}


def act(action, a, body, query):
    """One button press from the web page."""
    if action == "show":
        return show(str(a.get("name", "")))
    if action == "off":
        return strip(["set_power", "off"])
    if action == "dim":
        return strip(["set_brightness", min(100, max(0, int(a.get("level", 50))))])
    if action == "reset":
        return reset()
    if action == "scan":
        return scan()
    if action == "config":
        if "strip" in a:
            if not re.fullmatch(r"[0-9A-Fa-f:-]{12,36}", str(a["strip"])):
                raise Problem("That does not look like a strip address.")
            config(strip=a["strip"], strip_name=str(a.get("strip_name", ""))[:60])
        if "rotate" in a:
            config(rotate=bool(a["rotate"]))
        return None
    if action == "import":
        return add_sign(body, query.get("name", [""])[0])
    if action == "delete":
        name = str(a.get("name", ""))
        if name not in names():
            raise Problem("No such sign.")
        (SIGN_DIR / f"{name}.gif").unlink()
        return None
    if action == "helper":
        return install_helper()
    raise Problem("Unknown request.")


def serve(port=8765, open_page=True):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import parse_qs, urlparse

    url = f"http://127.0.0.1:{port}"
    ours = {f"127.0.0.1:{port}", f"localhost:{port}"}
    busy = threading.Lock()                 # the strip takes one Bluetooth connection at a time

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") not in ours:        # a name that merely points at this computer is not us
                return self.reply(403, {"error": "forbidden"})
            path = urlparse(self.path).path
            sign = re.fullmatch(r"/signs/([a-z0-9_]+)\.gif", path)
            if path == "/":
                self.reply(200, (ROOT / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif path == "/api/state":
                self.reply(200, state())
            elif sign and (SIGN_DIR / f"{sign[1]}.gif").exists():
                self.reply(200, (SIGN_DIR / f"{sign[1]}.gif").read_bytes(), "image/gif")
            else:
                self.reply(404, {"error": "not found"})

        def do_POST(self):
            # Only our own page may press buttons. Another website cannot set this header without asking first
            # (a "preflight" request), and we never say yes.
            if self.headers.get("Host") not in ours or self.headers.get("X-Door-Sign") != "1":
                return self.reply(403, {"error": "forbidden"})
            length = int(self.headers.get("Content-Length") or 0)
            if length > 8 << 20:
                return self.reply(413, {"error": "That file is too big (8 MB at most)."})
            body, where = self.rfile.read(length), urlparse(self.path)
            action = where.path.rsplit("/", 1)[-1]
            uses_strip = action in ("show", "off", "dim", "reset", "scan")
            if uses_strip and not busy.acquire(blocking=False):
                return self.reply(409, {"error": "The strip is still busy with the last request. Give it a few seconds."})
            try:
                args = {} if action == "import" else json.loads(body or b"{}")
                result = act(action, args, body, parse_qs(where.query))
                self.reply(200, dict(state(), result=result))
            except (Problem, ValueError, TypeError, AttributeError) as e:
                self.reply(400, {"error": str(e) if isinstance(e, Problem) else "That request did not make sense."})
            finally:
                if uses_strip:
                    busy.release()

    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)      # this computer only, never the network
    except OSError:
        print(f"Door Sign is already running: {url}")
        return webbrowser.open(url) if open_page else None
    print(f"Door Sign is running at {url}   (press Ctrl-C here to stop it)")
    if open_page:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


# ---------- self-test and command line ----------
def check():
    """The picture pipeline end to end, without a strip."""
    big = Image.new("RGBA", (W * 8, H * 8))                               # enlarged, partly see-through, 1000+ colours
    big.putdata([(x // 8 * 4, y // 8 * 16, (x // 8 + y // 8) % 256, 255 if x >= 64 else 0)
                 for y in range(H * 8) for x in range(W * 8)])
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "big.png", Path(tmp) / "out.gif"
        big.save(src)
        first = load(src)
        assert first[0].size == (W, H) and first[0].getpixel((0, 0)) == (0, 0, 0), "see-through pixels should turn black"
        assert first[0].getpixel((63, 15)) == (252, 240, 78), "enlarged pixel art should shrink back exactly"
        frames = limit_colours(first * 2 + [Image.new("RGB", (W, H), (255, 0, 0))])
        save(out, frames)                   # asserts one colour table, and that the frames play back as drawn
        back = load(out)
        assert [f.tobytes() for f in back] == [f.tobytes() for f in frames], "a saved sign did not load back the same"
        assert back[0].rotate(180).rotate(180).tobytes() == back[0].tobytes()
    assert (slug("Out to Lunch!"), slug("../../x"), slug("")) == ("out_to_lunch", "x", "sign")
    print("ok: check")


def main(argv):
    cmd, rest = (argv[0], argv[1:]) if argv else ("web", [])
    if cmd in ("-h", "--help", "help"):
        return print(__doc__)
    if cmd == "check":
        return check()
    if cmd == "make":
        sys.exit(subprocess.call([sys.executable, str(ROOT / "make_signs.py")] + rest))
    if not any(SIGN_DIR.glob("*.gif")):     # a fresh copy: draw the example signs
        subprocess.check_call([sys.executable, str(ROOT / "make_signs.py")], stdout=sys.stderr)   # "list" prints names only
    if cmd == "web":
        return serve(open_page="--no-open" not in rest)
    if cmd == "list":
        return print("\n".join(names()))
    if cmd == "setup":
        setup(*rest[:1])
    elif cmd == "off":
        strip(["set_power", "off"])
    elif cmd == "dim":
        strip(["set_brightness", min(100, max(0, int(rest[0])))])
    elif cmd == "rotate":
        config(rotate=rest[0] == "on")      # takes effect the next time a sign is shown
    elif cmd == "reset":
        reset()
    elif cmd == "import":
        print(add_sign(rest[0], *rest[1:2]))
    elif cmd == "sheet":
        print(sheet(rest[0]))
    else:                                   # "show meeting", or just "meeting" (how the Mac helper calls it)
        show(rest[0] if cmd == "show" else cmd)
    print("ok:", *argv)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(str(e))
    except (IndexError, ValueError):
        sys.exit(__doc__)
