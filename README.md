# J.A.R.V.I.S. — your personal AI assistant

A first version of an Iron Man–style assistant you run on your own laptop. It has a HUD dashboard, talks and listens (in Chrome or Edge), remembers things about you, keeps notes and to-dos, does maths, and opens web searches. With an Anthropic API key it thinks with Claude and decides by itself when to use its tools.

![screenshot](docs/screenshot.png)

## How this relates to the video

The video ("How To Build JARVIS With AI", Kev Blackburn) builds a no-code version with **Lovable** (interface), **n8n** (workflows), **ElevenLabs** (voice) and an LLM. Because you want to become a software/AI engineer, this version is the same idea **written in real Python code**, so you can read and extend every piece:

| Video layer | Here |
|---|---|
| Interface (Lovable) | `web/index.html` — the HUD dashboard |
| Brain (ChatGPT/LLM) | `jarvis/brain.py` — Claude with tool use, plus an offline mode |
| Context & memory | `jarvis/memory.py` — facts, notes, to-dos, chat history in `data/memory.json` |
| Agents / workflows (n8n) | `jarvis/tools.py` — functions Jarvis can call; add your own |
| Voice (ElevenLabs) | `jarvis/voice.py` + browser speech as a free fallback |

## Run it (VS Code, Windows/Mac/Linux)

You need **Python 3.10+** and nothing else.

```bash
cd jarvis
python -m jarvis.server        # then open http://127.0.0.1:8765 in Chrome or Edge
```

Or chat in the terminal: `python cli.py`

It starts in **offline mode** (free, no key). Try: "remember that I study computer science", "remind me to revise for exams", "what are my tasks", "what is 12*7", "search for python tutorials".

## Unlock full intelligence

1. Copy `.env.example` to `.env` (same folder as this README).
2. Put your Anthropic API key in `ANTHROPIC_API_KEY=` (from https://console.anthropic.com).
3. Optional: add `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` for the premium voice.
4. Restart the server. The top bar should say `MODE CLAUDE`.

`.env` is in `.gitignore`. Never commit it or paste keys into chats.

## Voice

* Click the glowing core, the 🎙 button, or press **Space**, then speak.
* Tick **Always listen for "Jarvis"** and say "Jarvis, what's on my list?"
* Voice input uses the browser's speech recognition, so use Chrome or Edge.

## Add a new skill (your first exercise)

Open `jarvis/tools.py`, write a function, and add it to `build_tools()` with a description and input schema. Claude reads the description to decide when to use it. Ideas: weather (free Open-Meteo API), open apps on your laptop, read your calendar, summarise a web page.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Roadmap

- [ ] Weather + news briefing ("Good morning, Jarvis")
- [ ] Control the laptop: open apps, folders, music
- [ ] Google Calendar and Gmail
- [ ] Streaming replies for faster speech
- [ ] Desktop app window and a true always-on wake word
