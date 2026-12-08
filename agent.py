"""PC Agent v1 — local AI agent (Gemini free API) that controls your PC.

Chalao:
    pip install -r requirements.txt
    .env file-e GEMINI_API_KEY boshao (aistudio.google.com theke free key)
    python agent.py

Kivabe kaj kore (agent loop):
    Tumi command dao -> Gemini tool beche ney -> tool PC-te chole
    -> result + screenshot (lagle) Gemini-ke ferot -> Gemini porer step ney
    -> kaj shesh hole tomake janay. Ekta command-e sorbochcho 12 step.
"""

import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

import tools


def _base_dir():
    # exe hole exe-r folder, na hole ei file-er folder
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = _base_dir()
load_dotenv(os.path.join(BASE_DIR, ".env"))


def save_api_key(key):
    env_path = os.path.join(BASE_DIR, ".env")
    lines = []
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as f:
            lines = [l for l in f if not l.strip().startswith("GEMINI_API_KEY=")]
    lines.append("GEMINI_API_KEY=%s\n" % key)
    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)


def get_api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    print("Gemini API key nai!")
    print("Free key nao: https://aistudio.google.com -> Get API key")
    key = input("Key-ta ekhane paste koro: ").strip()
    if not key:
        return None
    save_api_key(key)
    print("Key save kora hoyeche. Ar chaibe na.")
    return key


API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_STEPS = 12

SYSTEM = """Tumi ekta local AI agent, user-er Windows PC control koro.
User Bangla/English/Banglish-e ja bolbe tai koro — tool use kore.
Niyom:
- Ekbare ekta tool chalao, tar result dekhe porer step nao.
- Kothay click korte hobe bujhte screenshot tool use koro, tarpor chobi dekhe click/type koro.
- File delete/format/shutdown-er moto bipodjonok kaj user na bolle korbe na.
- Kaj shesh hole Banglish-e choto kore janio ki korle.
"""


def main():
    api_key = get_api_key()
    if not api_key:
        return

    client = genai.Client(api_key=api_key)
    tool = types.Tool(function_declarations=tools.FUNCTION_DECLARATIONS)
    config = types.GenerateContentConfig(tools=[tool], system_instruction=SYSTEM)

    print("PC Agent v1 cholche (model: %s)." % MODEL)
    print("Ber hote 'exit' likho, history clear korte 'clear' likho.")
    print("Voice command dite 'voice' likho (10 sec shunbe, 'voice 15' likhle 15 sec).\n")

    history = []
    while True:
        user = input("Tumi: ").strip()
        if user.lower() in ("exit", "quit"):
            print("Bye!")
            break
        if user.lower() == "clear":
            history = []
            print("History clear kora hoyeche.")
            continue
        if not user:
            continue

        voice_mode = False
        if user.lower().startswith("voice"):
            parts = user.split()
            secs = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 10
            try:
                import voice as voice_mod
            except ImportError:
                print("Voice-er package nai — pip install -r requirements.txt dao.")
                continue
            wav = voice_mod.record(secs)
            user = voice_mod.transcribe(client, MODEL, wav)
            print("Shunlam:", user)
            if not user:
                print("Kichu shona jayni, abar bolo.")
                continue
            voice_mode = True

        history.append(types.Content(role="user", parts=[types.Part.from_text(text=user)]))

        done = False
        final_text = ""
        for _step in range(MAX_STEPS):
            resp = client.models.generate_content(model=MODEL, contents=history, config=config)
            cand = resp.candidates[0]
            history.append(cand.content)
            calls = [p.function_call for p in cand.content.parts if p.function_call]
            if not calls:
                final_text = resp.text or ""
                print("Agent:", final_text)
                done = True
                break
            for call in calls:
                print("  [tool] %s %s" % (call.name, dict(call.args)))
                result, image = tools.execute(call.name, dict(call.args))
                history.append(types.Content(role="function", parts=[
                    types.Part.from_function_response(
                        name=call.name, response={"result": result})
                ]))
                if image:
                    history.append(types.Content(role="user", parts=[
                        types.Part.from_bytes(data=image, mime_type="image/png"),
                        types.Part.from_text(
                            text="Ei screenshot-ta dekhe porer step nao."),
                    ]))
        if not done:
            print("Agent: %d step-e shesh hoyni, abar cheshta koro." % MAX_STEPS)
        elif voice_mode and final_text:
            voice_mod.speak(final_text)


if __name__ == "__main__":
    main()
