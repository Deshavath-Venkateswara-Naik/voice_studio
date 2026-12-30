"""Telugu text to speech: one endpoint in front of VoiceStudio's OmniVoice model."""
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.security import APIKeyHeader

from telugu_text import normalize

VOICESTUDIO = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900")
HEADERS = {"Authorization": f"Bearer {os.environ['OMNIVOICE_API_KEY']}"}
API_KEY = os.environ["TTS_API_KEY"]
LICENSE_REPO = "k2-fsa/OmniVoice"
MAX_CLIP_BYTES = 20 * 1024 * 1024
RESULTS = Path(os.environ.get("RESULTS_DIR", "results"))

app = FastAPI(title="Telugu TTS")


def check_key(key: Annotated[str | None, Depends(APIKeyHeader(name="X-API-Key", auto_error=False))]) -> None:
    if not secrets.compare_digest((key or "").encode(), API_KEY.encode()):
        raise HTTPException(401, "Missing or wrong X-API-Key")


def save(text: str, audio: bytes) -> str:
    """Store the text and its speech as <name>.txt and <name>.wav; return the name."""
    name = f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{secrets.token_hex(2)}"
    owner = RESULTS.stat()
    for path, content in ((RESULTS / f"{name}.txt", text.encode()), (RESULTS / f"{name}.wav", audio)):
        path.write_bytes(content)
        os.chown(path, owner.st_uid, owner.st_gid)  # the container runs as root
    return name


@app.get("/health")
async def health() -> dict:
    """Is VoiceStudio reachable, and has the model licence been accepted?"""
    try:
        async with httpx.AsyncClient(base_url=VOICESTUDIO, headers=HEADERS, timeout=10) as client:
            r = await client.get(f"/models/licenses/acceptance/{LICENSE_REPO}")
            r.raise_for_status()
        return {"voicestudio": "up", "licence_accepted": r.json()["accepted"]}
    except httpx.HTTPError:
        return {"voicestudio": "down", "licence_accepted": None}


@app.post("/tts", dependencies=[Depends(check_key)], response_class=Response, responses={200: {"content": {"audio/wav": {}}}})
async def tts(
    text: Annotated[str, Form(min_length=1, max_length=10_000, description="Telugu text")],
    gender: Annotated[Literal["female", "male"], Form()] = "female",
    age: Annotated[Literal["child", "teenager", "young adult", "middle-aged", "elderly"], Form()] = "young adult",
    pitch: Annotated[Literal["very low", "low", "moderate", "high", "very high"], Form()] = "moderate",
    speed: Annotated[float, Form(ge=0.5, le=2.0)] = 1.0,
    steps: Annotated[int, Form(ge=2, le=64, description="16 = faster, 32 = better quality")] = 16,
    seed: Annotated[int, Form(ge=0, description="Same seed and settings = same voice")] = 42,
    ref_audio: Annotated[UploadFile | None, File(description="3-10 s clip to clone, with the speaker's consent")] = None,
    ref_text: Annotated[str | None, Form(description="Exact words spoken in ref_audio")] = None,
) -> Response:
    """Speak Telugu text and return a WAV file. Only `text` is required.

    The text and audio are also saved in the results folder.

    With `ref_audio` the voice is cloned, and gender, age and pitch are ignored.
    """
    if not text.strip():
        raise HTTPException(422, "text is empty")
    spoken = normalize(text.strip())
    data = {"text": spoken, "language": "te", "engine": "omnivoice",
            "speed": speed, "num_step": steps, "seed": seed}
    files = None
    if ref_audio:
        if not (ref_text and ref_text.strip()):
            raise HTTPException(422, "ref_text is required with ref_audio")
        clip = await ref_audio.read(MAX_CLIP_BYTES + 1)
        if len(clip) > MAX_CLIP_BYTES:
            raise HTTPException(413, "ref_audio is larger than 20 MB")
        files = {"ref_audio": (ref_audio.filename or "clip.wav", clip)}
        data["ref_text"] = ref_text.strip()
    else:
        data["instruct"] = f"{gender}, {age}, {pitch} pitch"

    try:
        async with httpx.AsyncClient(base_url=VOICESTUDIO, headers=HEADERS,
                                     timeout=httpx.Timeout(1800, connect=10)) as client:
            r = await client.post("/generate", data=data, files=files)
    except httpx.HTTPError as e:
        raise HTTPException(502, f"VoiceStudio did not answer: {type(e).__name__}") from e
    if r.is_error:
        if "model_licence_required" in r.text:
            raise HTTPException(503, "The OmniVoice licence has not been accepted. Run ./setup.sh")
        raise HTTPException(r.status_code if r.status_code in (400, 422, 429, 503) else 502, r.text[:600])
    name = save(text.strip(), r.content)
    return Response(r.content, media_type="audio/wav", headers={
        "X-Result-Name": name,
        "X-Audio-Duration": r.headers.get("X-Audio-Duration", ""),
        "X-Gen-Time": r.headers.get("X-Gen-Time", ""),
    })
