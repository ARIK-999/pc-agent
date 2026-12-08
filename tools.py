"""PC control tools for the local AI agent (Windows).

Prottekta tool-er kaj: agent ja korte chay (command chalano, app khola,
screen dekha, click/type kora, file pora/lekha) — eikhanei hoy.
"""

import io
import os
import subprocess

import pyautogui
import mss
from PIL import Image
from google.genai import types

pyautogui.FAILSAFE = False

# Bipodjonok command — egulo agent kokhono chalate parbe na.
BLOCKED = ["format ", "del /s", "rmdir /s", "shutdown", "diskpart", "reg delete"]


def run_command(command):
    low = command.lower()
    for b in BLOCKED:
        if b in low:
            return "BLOCKED: ei command-ta nirapod na, tai chalano hoyni: " + command
    try:
        p = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
        out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
        return out.strip()[:4000] or "(kono output nai)"
    except subprocess.TimeoutExpired:
        return "TIMEOUT: command 60 sec-e shesh hoyni."
    except Exception as e:
        return "ERROR: " + str(e)


def open_app(name):
    try:
        subprocess.Popen("start " + name, shell=True)
        return name + " khola hocche."
    except Exception as e:
        return "ERROR: " + str(e)


def screenshot():
    """Screen-er chobi PNG bytes hishebe dey (agent chobi-ta dekhte pare)."""
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[1])
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        img = img.resize((int(img.width * 0.6), int(img.height * 0.6)))
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue()


def click(x, y):
    pyautogui.click(int(x), int(y))
    return "Clicked (%s, %s)." % (x, y)


def type_text(text):
    pyautogui.typewrite(text, interval=0.02)
    return "Typed."


def press_key(key):
    pyautogui.press(key)
    return "Pressed %s." % key


def list_files(path):
    try:
        return "\n".join(os.listdir(path))[:4000]
    except Exception as e:
        return "ERROR: " + str(e)


def read_file(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            return f.read()[:4000]
    except Exception as e:
        return "ERROR: " + str(e)


def write_file(path, content):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return "Saved: " + path
    except Exception as e:
        return "ERROR: " + str(e)


# ---------- Gemini function declarations ----------

def _decl(name, desc, props, required):
    return types.FunctionDeclaration(
        name=name,
        description=desc,
        parameters=types.Schema(
            type="OBJECT",
            properties={
                k: types.Schema(type=t, description=d) for k, (t, d) in props.items()
            },
            required=required,
        ),
    )


FUNCTION_DECLARATIONS = [
    _decl("run_command", "PC-te ekta shell command chalao (cmd, dir, ipconfig, notepad file khola ityadi).",
          {"command": ("STRING", "Je command chalate hobe")}, ["command"]),
    _decl("open_app", "PC-te ekta app kholo.",
          {"name": ("STRING", "App-er nam, jemon chrome, notepad, calculator, explorer")}, ["name"]),
    _decl("screenshot", "Screen-er chobi nao — chobi dekhe kothay click korte hobe bujhte parbe.",
          {}, []),
    _decl("click", "Screen-er nirdishto jaygay mouse click koro (screenshot-er coordinate use koro).",
          {"x": ("INTEGER", "X coordinate"), "y": ("INTEGER", "Y coordinate")}, ["x", "y"]),
    _decl("type_text", "Keyboard diye text type koro.",
          {"text": ("STRING", "Je text type korte hobe")}, ["text"]),
    _decl("press_key", "Ekta key chapleo (enter, tab, esc, win, ctrl ityadi).",
          {"key": ("STRING", "Key-r nam")}, ["key"]),
    _decl("list_files", "Ekta folder-e ki ki file ache dekho.",
          {"path": ("STRING", "Folder path")}, ["path"]),
    _decl("read_file", "Ekta file pore dekho.",
          {"path": ("STRING", "File path")}, ["path"]),
    _decl("write_file", "Ekta file-e lekho (notun file banano ba purono-ta bodlano).",
          {"path": ("STRING", "File path"), "content": ("STRING", "Je lekha save korte hobe")},
          ["path", "content"]),
]


def execute(name, args):
    """Tool chalao. Returns (text_result, image_bytes_or_None)."""
    if name == "run_command":
        return run_command(args["command"]), None
    if name == "open_app":
        return open_app(args["name"]), None
    if name == "screenshot":
        return "Screenshot neoa hoyeche (niche chobi-ta dekho).", screenshot()
    if name == "click":
        return click(args["x"], args["y"]), None
    if name == "type_text":
        return type_text(args["text"]), None
    if name == "press_key":
        return press_key(args["key"]), None
    if name == "list_files":
        return list_files(args["path"]), None
    if name == "read_file":
        return read_file(args["path"]), None
    if name == "write_file":
        return write_file(args["path"], args["content"]), None
    return "Unknown tool: " + name, None
