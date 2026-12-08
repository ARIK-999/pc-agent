"""JARVIS mode — real-time voice agent (Gemini Live API).

"Hey Jarvis" bollei shunbe, mukhe uttor dibe, ar PC control korbe.
Jotil holeo ashol JARVIS-er moto: live voice, interrupt kora jay, tool use kore.

Chalao:
    pip install -r requirements.txt
    .env-e GEMINI_API_KEY boshao (aistudio.google.com theke free key)
    python jarvis.py

Kivabe kaj kore:
    1. Wake word: mic shobshomoy shunche, "Hey Jarvis" shunlei jage
       (openWakeWord — free, offline, kono key lage na)
    2. Live session: Gemini Live API-te voice chat chole (WebSocket),
       tumi bolle uttor dibe, majhkhane thamate parbe
    3. Tool: agent PC control kore (tools.py-r eki 9-ta tool)
    4. Kotha shesh: Enter chapleo, ba "bye" bolleo — abar wake word shunbe

Note: prothombar chalale openWakeWord "hey_jarvis" model-ta internet
theke download korbe (ekbar-i lage).
"""

import asyncio
import os
import queue
import sys
import threading

import numpy as np
import sounddevice as sd
from dotenv import load_dotenv
from google import genai
from google.genai import types
from openwakeword.model import Model as WakeModel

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
LIVE_MODEL = os.getenv("GEMINI_LIVE_MODEL", "gemini-2.5-flash-native-audio-preview-09-2025")
VOICE = os.getenv("JARVIS_VOICE", "Charon")  # shanto, govir purush kontho (JARVIS-er moto)

MIC_RATE = 16000   # mic: 16kHz
PLAY_RATE = 24000  # Gemini-r voice: 24kHz
CHUNK = 1280       # 80ms @ 16kHz (wake word-er jonno)

SYSTEM = """Tumi JARVIS — user-er personal AI assistant, Iron Man-er JARVIS-er moto.
Shanto, nikhut, ar choto kore kotha bolo. User-ke "Sir" bole dako.
User je bhashay kotha bole (Bangla, Banglish, English) shei bhashay uttor dao.
Tumi PC control korte paro (tools ache) — user ja bolbe tai koro.
Bipodjonok kaj (delete/format/shutdown) user na bolle korbe na.
User "bye", "thank you that's all" ba "goodbye" bolle choto kore biday nao.
"""

# ---------------- mic + speaker ----------------

mic_q = queue.Queue()
play_q = queue.Queue()


def _mic_callback(indata, frames, time_info, status):
    mic_q.put(bytes(indata))


def _player_thread():
    with sd.OutputStream(samplerate=PLAY_RATE, channels=1, dtype="int16") as out:
        while True:
            data = play_q.get()
            if data is None:
                return
            out.write(np.frombuffer(data, dtype=np.int16))


# ---------------- wake word ----------------

def wait_for_wake_word(wake):
    print("\n[JARVIS] 'Hey Jarvis' bolo... (Ctrl+C diye bondho)")
    with sd.InputStream(samplerate=MIC_RATE, channels=1, dtype="int16",
                        blocksize=CHUNK, callback=_mic_callback):
        while True:
            chunk = mic_q.get()
            audio = np.frombuffer(chunk, dtype=np.int16)
            if wake.predict(audio).get("hey_jarvis", 0) > 0.5:
                # mic queue khali koro (purono audio jeno live-e na jay)
                while not mic_q.empty():
                    mic_q.get_nowait()
                print("[JARVIS] Ji, Sir?")
                return


# ---------------- live conversation ----------------

async def run_conversation(client):
    config = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE)
            )
        ),
        system_instruction=SYSTEM,
        tools=[types.Tool(function_declarations=tools.FUNCTION_DECLARATIONS)],
    )

    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def wait_enter():
        try:
            input()
        except EOFError:
            pass
        loop.call_soon_threadsafe(stop.set)

    threading.Thread(target=wait_enter, daemon=True).start()
    print("[JARVIS] Kotha bolo... (thamte Enter chapleo)")

    async with client.aio.live.connect(model=LIVE_MODEL, config=config) as session:
        async def mic_sender():
            while not stop.is_set():
                chunk = await asyncio.to_thread(mic_q.get)
                if stop.is_set():
                    return
                await session.send_realtime_input(
                    audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                )

        sender = asyncio.create_task(mic_sender())
        mic_stream = sd.InputStream(samplerate=MIC_RATE, channels=1, dtype="int16",
                                    blocksize=CHUNK, callback=_mic_callback)
        mic_stream.start()
        try:
            async for response in session.receive():
                if stop.is_set():
                    break
                if response.server_content and response.server_content.interrupted:
                    while not play_q.empty():
                        play_q.get_nowait()
                if response.data is not None:
                    play_q.put(response.data)
                if response.tool_call:
                    fns = []
                    for fc in response.tool_call.function_calls:
                        print("  [tool] %s %s" % (fc.name, dict(fc.args)))
                        result, image = tools.execute(fc.name, dict(fc.args))
                        if image is not None:
                            result += (" (Note: live voice mode-e ami chobi dekhte "
                                       "pari na, text mode use koro.)")
                        fns.append(types.FunctionResponse(
                            name=fc.name, response={"result": result}, id=fc.id))
                    await session.send_tool_response(function_responses=fns)
        finally:
            sender.cancel()
            mic_stream.stop()
            mic_stream.close()
            while not play_q.empty():
                play_q.get_nowait()


def main():
    api_key = get_api_key()
    if not api_key:
        return

    client = genai.Client(api_key=api_key)
    print("[JARVIS] Wake word model load hocche (prothombar download hote pare)...")
    wake = WakeModel(wakeword_models=["hey_jarvis"], inference_framework="onnx")

    threading.Thread(target=_player_thread, daemon=True).start()
    print("JARVIS ready.")

    while True:
        wait_for_wake_word(wake)
        try:
            asyncio.run(run_conversation(client))
        except Exception as e:
            print("[JARVIS] Session-e somossa:", e)
        print("[JARVIS] Ghumalam. Abar 'Hey Jarvis' bolo.")


if __name__ == "__main__":
    main()
