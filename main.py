"""Bhaiya, Ruko! The server.

    python -m uvicorn main:app --port 8010          then open http://localhost:8010
"""
import base64
import io
import logging
import os
import pathlib
import time
import wave
from collections import defaultdict, deque

from fastapi import FastAPI, File, Form, Request, Response, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from ruko import decide, sarvam, tasks

ROOT = pathlib.Path(__file__).resolve().parent
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("ruko")
app = FastAPI(title="Bhaiya, Ruko!", docs_url=None, redoc_url=None, openapi_url=None)

ON_VERCEL = bool(os.getenv("VERCEL"))
STATUS = {"off": 503, "key": 503, "busy": 429, "down": 502}
MAX_SECONDS, MAX_BYTES = 16, 700_000


class Limits:
    """Keeps a public demo from using up the credits. Counts live in memory, so each server has its own."""

    def __init__(self, per_minute, per_day, everyone_per_day):
        self.per_minute, self.per_day, self.everyone = per_minute, per_day, everyone_per_day
        self.seen, self.all = defaultdict(deque), deque()

    def allow(self, who, now=None):
        now = now or time.time()
        mine = self.seen[who]
        for q in (mine, self.all):
            while q and q[0] < now - 86_400:
                q.popleft()
        if (len(self.all) >= self.everyone or len(mine) >= self.per_day
                or sum(t > now - 60 for t in mine) >= self.per_minute):
            return False
        mine.append(now)
        self.all.append(now)
        return True


limits = Limits(20, 400, int(os.getenv("DAILY_LIMIT") or 1500))


def problem(kind, status):
    return JSONResponse({"error": kind}, status_code=status)


@app.exception_handler(sarvam.Trouble)
async def trouble(_, e):
    log.error("%s: %s", e.kind, e)
    return problem(e.kind, STATUS[e.kind])


def allowed(request):
    who = request.headers.get("x-real-ip") or (request.client.host if request.client else "?")
    if not sarvam.ready():
        raise sarvam.Trouble("off")
    if not limits.allow(who):
        raise sarvam.Trouble("busy", "our own daily or per minute limit")


async def sound(upload):
    """The uploaded wav if it is one we can use, else None."""
    data = await upload.read(MAX_BYTES + 1)
    try:
        with wave.open(io.BytesIO(data)) as w:
            seconds = w.getnframes() / w.getframerate()
            good = w.getnchannels() == 1 and w.getsampwidth() == 2
    except (wave.Error, EOFError, ZeroDivisionError):
        return None
    return data if good and len(data) <= MAX_BYTES and 0.3 <= seconds <= MAX_SECONDS else None


@app.get("/api/status")
def status():
    return {"live": sarvam.ready()}


@app.post("/api/hear")
async def hear(request: Request, audio: UploadFile = File(), lang: str = Form("hi")):
    """A few seconds of street sound -> who is calling out, if anyone."""
    data = await sound(audio)
    if data is None or lang not in sarvam.LANGUAGES:
        return problem("audio", 422)
    allowed(request)
    start = time.perf_counter()
    answer = await decide.listen(data, lang)
    return {**answer, "seconds": round(time.perf_counter() - start, 2)}


@app.post("/api/tasks")
async def make_tasks(request: Request, text: str = Form("", max_length=240), audio: UploadFile | None = File(None),
                     lang: str = Form("hi"), home: str = Form("", max_length=60), woman: bool = Form(False)):
    """What you need, typed or spoken -> tasks, each with the shout already recorded."""
    if lang not in sarvam.LANGUAGES:
        return problem("language", 422)
    if audio is not None:
        data = await sound(audio)
        if data is None:
            return problem("audio", 422)
        allowed(request)
        text = await sarvam.hear(data, "any")
    else:
        allowed(request)
    text = " ".join(text.split())
    made = await tasks.plan(text, lang, home) if len(text) > 1 else []
    voices = await sarvam.gather([lambda t=t: tasks.shout(t["line"], lang, woman) for t in made])
    for t, voice in zip(made, voices):
        if isinstance(voice, Exception):
            raise voice
        t["audio"] = "data:audio/mpeg;base64," + base64.b64encode(voice).decode()
    return {"heard": text, "tasks": made}


kept = {}


@app.get("/api/ruko/{lang}")
async def just_stop(request: Request, lang: str, woman: bool = False):
    """The plain "brother, wait!" in the language of the street. Fixed words, so nobody can make it say anything else."""
    if lang not in tasks.WAIT:
        return problem("language", 404)
    if (lang, woman) not in kept:
        allowed(request)
        kept[lang, woman] = await tasks.shout(tasks.WAIT[lang], lang, woman)
    return Response(kept[lang, woman], media_type="audio/mpeg",
                    headers={"Cache-Control": "public, max-age=86400, s-maxage=31536000"})


if ON_VERCEL:       # there, public/ is served by the CDN before a request ever gets here
    @app.get("/")
    def home():
        return RedirectResponse("/index.html")
else:
    app.mount("/", StaticFiles(directory=ROOT / "public", html=True))
