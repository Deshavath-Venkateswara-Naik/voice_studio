# Telugu TTS API

One FastAPI endpoint that turns Telugu text into speech with
[VoiceStudio](https://github.com/debpalash/VoiceStudio) and its OmniVoice model.
Everything runs locally in Docker.

## Set up (once)

Run `./setup.sh` in a terminal. It starts the services, shows the **OmniVoice**
licence, and downloads the model (about 3.3 GB) after you type `yes`.
There is no web UI to use.

The OmniVoice weights are licensed for **non-commercial use only** (CC-BY-NC).
VoiceStudio itself is AGPL-3.0.

## Use

Every `/tts` request needs the `TTS_API_KEY` from `.env` in an `X-API-Key` header.
In the browser, open http://127.0.0.1:8000/docs and click **Authorize** first. From a terminal:

```bash
KEY=$(grep ^TTS_API_KEY= .env | cut -d= -f2-)
curl -f http://127.0.0.1:8000/tts -H "X-API-Key: $KEY" --form-string "text=నమస్కారం, మీ బిల్లు ₹500" -o speech.wav
```

From another app (Python):

```python
import os, httpx

r = httpx.post("http://127.0.0.1:8000/tts", headers={"X-API-Key": os.environ["TTS_API_KEY"]},
               data={"text": "నమస్కారం", "gender": "female"}, timeout=1800)
r.raise_for_status()
open("speech.wav", "wb").write(r.content)
```

Keep the key on your app's server, not in browser or mobile code.

`POST /tts` takes form fields and returns a WAV file. Only `text` is required.

| Field | Default | Values |
| --- | --- | --- |
| `text` | | Telugu text, up to 10,000 characters |
| `gender` | `female` | `female`, `male` |
| `age` | `young adult` | `child`, `teenager`, `young adult`, `middle-aged`, `elderly` |
| `pitch` | `moderate` | `very low`, `low`, `moderate`, `high`, `very high` |
| `speed` | `1.0` | 0.5 to 2.0 |
| `steps` | `16` | 2 to 64; 32 is better quality and slower |
| `seed` | `42` | Any whole number; change it for a different voice |
| `ref_audio`, `ref_text` | | A 3-10 s clip to clone and its exact words. Get the speaker's consent. |

Each request is also saved in `results/` as a pair with the same name: `.txt` (your text) and
`.wav` (the speech). Nothing is deleted automatically, so clear out old files yourself.

Numbers, ₹, %, times and phone numbers are read out as Telugu words (`telugu_text.py`).

The API only listens on this machine. Put HTTPS in front of it before opening it up.

Stop with `docker compose down`. Run the number tests with `python3 -m unittest`.
