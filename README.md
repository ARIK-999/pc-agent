# PC Agent v1 — tor nijer local AI agent (PC control kore)

Vibe-code kora custom software-er starter. Eita ekta AI agent jeta tor PC-te chole
ar tor kotha shune PC control korte pare: app khola, command chalano, screen dekha,
click/type kora, file pora/lekha.

## Chalano (PC-te)

```
pip install -r requirements.txt
```

`.env.example`-ke copy kore `.env` baniye `GEMINI_API_KEY`-er jaygay key boshao.
Free key: https://aistudio.google.com → Get API key (card lage na).

```
python agent.py
```

Tarpor likho, jemon:
- `chrome kholo`
- `amar desktop-e ki ki file ache dekhao`
- `notepad khule "hello" likho`
- `ekta file banau: C:\Users\...\test.txt, vitore "ami pc agent" likho`

Ber hote `exit` likho, history clear korte `clear` likho.

## Voice command (kotha bole)

`voice` likhle agent 10 sec shunbe (mic lage), Gemini kotha-ta text banabe,
shei text-i command hoye jabe, ar agent-er uttor voice-e bole dibe (Bangla voice)।
Beshikhon bolte chaile `voice 15` likho (15 sec).

```
Tumi: voice
  [voice] Shunchi... 10 sec bolo
Shunlam: chrome kholo
  [tool] open_app {'name': 'chrome'}
Agent: Chrome khola hoyeche.
  (voice-eo bole dibe)
```

- Voice input: mic record (sounddevice) → Gemini audio transcribe kore (free API).
- Voice output: edge-tts (free, internet lage), Bangla voice `bn-BD-TanvirNeural`.
- Aro real-time kotha bolte chaile Gemini Live API ache (WebSocket-e live voice),
  jarvis.py-te shetai kora hoyeche — niche dekho.

## JARVIS mode (real-time voice, "Hey Jarvis")

Jotil holeo ashol JARVIS-er moto — live voice-e kotha, majhkhane thamano jay,
"Hey Jarvis" bollei jage:

```
python jarvis.py
```

- **Wake word:** "Hey Jarvis" — openWakeWord (free, offline, kono key lage na).
  Prothombar model-ta internet theke download hobe (ekbar-i).
- **Live voice:** Gemini Live API (WebSocket) — mukhe kotha bole, mukhe uttor dey,
  voice "Charon" (shanto purush kontho). `.env`-e `JARVIS_VOICE` bodle voice bodlano jay.
- **Tool:** `tools.py`-r eki 9-ta tool diye PC control kore.
- **Thamte:** Enter chapleo, ba "bye" bolleo — abar wake word shunbe.
- Live model bodlate: `.env`-e `GEMINI_LIVE_MODEL=...` boshao
  (default: `gemini-2.5-flash-native-audio-preview-09-2025`; error dile
  AI Studio-te current Live model-er nam dekhe nio).
- Live mode-e screenshot-er chobi model dekhte pare na — chobi lagle text mode
  (`agent.py`) use koro.

## Kivabe kaj kore

```
Tumi: "chrome kholo"
  -> Gemini tool beche ney: open_app("chrome")
  -> tool PC-te chole, result ferot jay
  -> Gemini dekhe kaj hoyeche, tomake janay
```

- **Brain:** Gemini 2.5 Flash (free API, function calling ache). Pro chaile `.env`-e
  `GEMINI_MODEL=gemini-2.5-pro` boshao.
- **Chokh:** `screenshot` tool — agent screen-er chobi dekhe kothay click korte hobe bojhe.
- **Haat:** `click`, `type_text`, `press_key` (pyautogui), `run_command`, `open_app`,
  `list_files`, `read_file`, `write_file` — shob `tools.py`-te ache.
- Ekta command-e sorbochcho 12 step ney agent.

## Nirapotta

- `run_command`-e bipodjonok command (format, del /s, shutdown ityadi) block kora ache.
- Agent shudhu tor bola kaj-i kore — nije theke kichu delete/format kore na.
- API key `.env`-e thake, code-e kothao lekha thake na.
- History boro hole `clear` likhe notun session shuru koro (screenshot gulo history-te jome).

## Porer step (v2 idea)

- GUI: chat window (customtkinter diye)
- Groq API option (OpenAI-compatible endpoint, aro fast)
- Voice: kotha bole command deoa
- Auto-start: Windows start-er sathe agent chalu
