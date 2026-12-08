"""Voice input/output for PC Agent (Gemini free API + edge-tts).

Kivabe kaj kore:
  - Mic theke record -> Gemini audio-ta shune text banay (transcribe)
  - Shei text agent-er command hoye jay (ager motoi loop chole)
  - Agent-er uttor edge-tts diye bole deoa hoy (free, Bangla voice ache)
"""

import asyncio
import ctypes
import io
import os
import tempfile

import sounddevice as sd
import soundfile as sf
import edge_tts
from google.genai import types

SAMPLE_RATE = 16000


def _play_mp3(path):
    """Windows-e MP3 bajao (stdlib MCI — kono extra package lage na)."""
    mci = ctypes.windll.winmm.mciSendStringW
    mci('open "%s" type mpegvideo alias pcagentmp3' % path, None, 0, None)
    mci("play pcagentmp3 wait", None, 0, None)
    mci("close pcagentmp3", None, 0, None)


def record(seconds=10):
    """Mic theke record kore WAV bytes dey."""
    print("  [voice] Shunchi... %d sec bolo" % seconds)
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=1, dtype="int16")
    sd.wait()
    buf = io.BytesIO()
    sf.write(buf, audio, SAMPLE_RATE, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def transcribe(client, model, wav_bytes):
    """Gemini diye audio-theke text banay (hubohu)."""
    resp = client.models.generate_content(
        model=model,
        contents=[
            types.Part.from_bytes(data=wav_bytes, mime_type="audio/wav"),
            types.Part.from_text(
                text="Ei audio-ta hubohu transcribe koro, shudhu kotha-gulo likho."),
        ],
    )
    return (resp.text or "").strip()


async def _speak_async(text, voice="bn-BD-TanvirNeural"):
    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
    tmp.close()
    try:
        await edge_tts.Communicate(text, voice).save(tmp.name)
        _play_mp3(tmp.name)
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


def speak(text, voice="bn-BD-TanvirNeural"):
    """Text-ke voice-e bole (edge-tts, free, internet lage)."""
    if not text.strip():
        return
    asyncio.run(_speak_async(text, voice))
