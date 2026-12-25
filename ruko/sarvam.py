"""Every call to Sarvam is in this file.

    Saaras        writes down what someone shouted in the street
    Prism         decides whether that was a seller calling out, and which one. It also checks 105B's tasks
    Sarvam 105B   turns "give the old papers to the kabadiwala" into a task and a line to shout
    Bulbul        shouts it
"""
import asyncio
import base64
import contextlib
import json
import os
import pathlib

import httpx
from dotenv import load_dotenv
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from .vendors import VENDORS

ROOT = pathlib.Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
load_dotenv(ROOT.parent / ".env")       # one key for every project in the folder above, if this one has none

LANGUAGES = {"hi": "hi-IN", "mr": "mr-IN", "gu": "gu-IN", "pa": "pa-IN", "bn": "bn-IN", "kn": "kn-IN", "ta": "ta-IN", "te": "te-IN", "en": "en-IN"}


class Trouble(Exception):
    """Something to tell the person about. kind is one of: off, key, busy, down"""

    def __init__(self, kind, detail=""):
        super().__init__(detail)
        self.kind = kind


def ready():
    return bool(os.getenv("SARVAM_API_KEY"))


def connection():
    return httpx.AsyncClient(timeout=25)


@contextlib.asynccontextmanager
async def client():
    if not ready():
        raise Trouble("off", "SARVAM_API_KEY is not set")
    async with connection() as http:
        yield AsyncSarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], httpx_client=http)


async def _ask(call):
    try:
        return await call
    except ApiError as e:
        kind = "key" if e.status_code in (401, 403) else "busy" if e.status_code in (402, 429) else "down"
        raise Trouble(kind, f"Sarvam answered {e.status_code}: {str(e.body)[:300]}") from e
    except httpx.HTTPError as e:
        raise Trouble("down", f"{type(e).__name__}: {e}") from e


async def hear(wav, lang="hi"):
    """What was said in a few seconds of street sound. Empty if nothing was."""
    async with client() as sarvam:
        r = await _ask(sarvam.speech_to_text.transcribe(
            file=("street.wav", wav, "audio/wav"), model="saaras:v4", mode="transcribe",
            language_code=LANGUAGES.get(lang, "unknown")))
    return (r.transcript or "").strip()


CALLING = {
    "instructions": (
        "A phone at the window of an Indian home wrote this down. The speech recognition makes mistakes. "
        "Is a street seller, or a cart, truck or repairman passing by, calling out to customers here?"),
    "criteria": {
        "true": "A street call: names of goods or a service, often repeated, with words like le lo, bech lo, wala, "
                "aa gayi, theek kara lo, or a truck announcing that it has come for the garbage. It speaks to everyone in "
                "the street. Other people's talk may be mixed in.",
        "false": "Only ordinary talk: someone chatting, asking or telling a person they know something, on the phone, "
                 "or talking ABOUT a seller, such as whether he came, what he was paid, or what to cook."}}
WHO = {
    "instructions": "If a street seller is calling out, what does he sell or do? Use the goods that are named.",
    "criteria": {**{k: f"He {v['does']}" for k, v in VENDORS.items()}, "other": "Something else, or it is not clear"}}


async def judge(text):
    """Ask Prism two things at once. Returns (chance that a seller is calling, {"kabadi": 0.93, ...})"""
    async with client() as sarvam:
        r = await _ask(sarvam.decisions.create(
            model="sarvam-prism", state={"heard_at_the_window": text},
            questions={"calling": {"type": "noul", **CALLING}, "who": {"type": "choice", **WHO}}))
    return r.answers["calling"].noul, dict(r.answers["who"].probabilities)


async def check(said, needs):
    """Did the person really ask for these? needs is [(seller, need)]. Returns a chance for each.

    105B sometimes adds a task nobody asked for ("what is the weather" -> "buy bananas"). Two questions catch it."""
    questions = {}
    for i, (who, need) in enumerate(needs):
        v = VENDORS[who]
        questions[f"asked{i}"] = {"type": "noul", "instructions": f"Is the person asking for this: {need}?"}
        questions[f"fits{i}"] = {"type": "noul", "instructions":
                                 f"Would a {v['name']}, who {v['does']}, be the right one to help this person with what they said?"}
    async with client() as sarvam:
        r = await _ask(sarvam.decisions.create(
            model="sarvam-prism", state={"message_from_the_person_at_home": said}, questions=questions))
    return [min(r.answers[f"asked{i}"].noul, r.answers[f"fits{i}"].noul) for i in range(len(needs))]


async def speak(text, voice="aditya_hi_sales", code="hi-IN", pace=1.0, rate=24000, codec="mp3"):
    async with client() as sarvam:
        r = await _ask(sarvam.text_to_speech.convert(
            text=text, language_code=code, model=os.getenv("TTS_MODEL") or "bulbul:v4-flash", speaker=voice,
            pace=pace, speech_sample_rate=rate, output_audio_codec=codec))
    return base64.b64decode(r.audios[0])


async def think(system, user, schema=None, name="answer", limit=1500):
    """One question to Sarvam 105B. With a schema, returns the parsed JSON."""
    extra = {"response_format": {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}}} if schema else {}
    async with client() as sarvam:
        r = await _ask(sarvam.chat.completions(
            model="sarvam-105b", messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.2, max_tokens=limit, reasoning_effort="low", **extra))
    text = r.choices[0].message.content or ""
    if not schema:
        return text.strip()
    try:
        return json.loads(text[text.index("{"): text.rindex("}") + 1])
    except ValueError as e:
        raise Trouble("down", f"105B did not return JSON: {text[:200]}") from e


async def gather(jobs, at_once=4):
    """Run many calls, a few at a time. A failed one comes back as its exception."""
    gate = asyncio.Semaphore(at_once)

    async def one(job):
        async with gate:
            for wait in (2, 6, 15, None):
                try:
                    return await job()
                except Trouble as e:
                    if e.kind != "busy" or wait is None:
                        return e
                    await asyncio.sleep(wait)
    return await asyncio.gather(*(one(j) for j in jobs))
