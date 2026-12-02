"""Optional premium voice with ElevenLabs (the video uses this). Without a key,
the web UI uses your browser's built-in speech, which is free."""
import json
import urllib.request

from . import config


def elevenlabs_available() -> bool:
    return bool(config.ELEVENLABS_API_KEY and config.ELEVENLABS_VOICE_ID)


def synthesize(text: str) -> bytes:
    """Returns MP3 audio bytes for the text."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{config.ELEVENLABS_VOICE_ID}"
    req = urllib.request.Request(
        url, method="POST",
        data=json.dumps({"text": text[:2500], "model_id": "eleven_turbo_v2_5"}).encode(),
        headers={"xi-api-key": config.ELEVENLABS_API_KEY, "content-type": "application/json",
                 "accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()
