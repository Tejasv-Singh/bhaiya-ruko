import csv
import io
import json
import pathlib
import wave

import pytest
from fastapi.testclient import TestClient

import main
from ruko import decide, sarvam, tasks
from ruko.vendors import VENDORS, spot
from tests import fake_sarvam as fake

ROOT = pathlib.Path(__file__).resolve().parent.parent


def clip(seconds=2.0, channels=1):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(channels), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(b"\1\0" * int(16000 * seconds) * channels)
    return out.getvalue()


@pytest.fixture
def web(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-1234")
    monkeypatch.setattr(sarvam, "connection", fake.connection)
    monkeypatch.setattr(main, "limits", main.Limits(1000, 1000, 1000))
    main.kept.clear()
    fake.calls.clear()
    fake.hears["text"] = "कबाड़ी वाला, रद्दी पेपर"
    return TestClient(main.app)


def hear(web, audio=None, lang="hi"):
    return web.post("/api/hear", files={"audio": ("a.wav", audio or clip(), "audio/wav")}, data={"lang": lang})


def test_stops_the_kabadiwala(web):
    got = hear(web).json()
    assert got["who"] == "kabadi" and got["sure"]


def test_does_not_stop_people_talking_about_him(web):
    fake.hears["text"] = "कल वो कबाड़ी वाला आया था क्या?"
    got = hear(web).json()
    assert got["who"] is None and not got["sure"]


def test_silence_costs_no_decision(web):
    fake.hears["text"] = ""
    assert hear(web).json()["who"] is None
    assert not any("decision" in c for c in fake.calls)


@pytest.mark.parametrize("bad", [b"not a wav", clip(0.1), clip(20), clip(2, 2)])
def test_refuses_sound_it_cannot_use(web, bad):
    assert hear(web, bad).status_code == 422
    assert not fake.calls


def test_a_task_comes_back_with_its_shout(web):
    got = web.post("/api/tasks", data={"text": "purane akhbaar kabadi ko dene hain"}).json()["tasks"]
    assert got[0]["who"] == "kabadi" and got[0]["audio"].startswith("data:audio/mpeg;base64,") and "रुक" in got[0]["line"]


def test_drops_a_task_nobody_asked_for(web):
    assert [t["who"] for t in web.post("/api/tasks", data={"text": "akhbaar dene hain"}).json()["tasks"]] == ["kabadi"]


def test_half_a_word_is_nothing(web):
    fake.hears["text"] = "बी।"
    assert hear(web).json()["who"] is None
    fake.hears["text"] = "பூ!"        # "flowers" in Tamil is one letter long
    assert hear(web, lang="ta").json()["who"] == "phool"


def test_a_spoken_task(web):
    fake.hears["text"] = "कबाड़ी को अख़बार देने हैं"
    got = web.post("/api/tasks", files={"audio": ("a.wav", clip(), "audio/wav")}).json()
    assert got["heard"] == "कबाड़ी को अख़बार देने हैं" and got["tasks"]


def test_not_a_street_task(web):
    assert web.post("/api/tasks", data={"text": "remind me to call mom"}).json()["tasks"] == []


def test_the_plain_shout_is_made_once(web):
    for _ in range(3):
        assert web.get("/api/ruko/kn").status_code == 200
    assert len(fake.calls) == 1
    assert web.get("/api/ruko/xx").status_code == 404


def test_without_a_key(web, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY")
    assert hear(web).status_code == 503
    assert web.get("/api/status").json() == {"live": False}


def test_limits():
    limit = main.Limits(2, 3, 100)
    assert [limit.allow("a", t) for t in (0.1, 1, 2, 70, 71)] == [True, True, False, True, False]
    assert limit.allow("b", 2)


def test_every_street_call_names_its_seller():
    for r in csv.DictReader(open(ROOT / "tests/calls.tsv", encoding="utf-8"), delimiter="\t"):
        if r["who"] != "nobody":
            assert spot(r["text"])[0][0] == r["who"], r["id"]


def test_prism_settles_ties():
    assert decide.pick([("kabadi", 1), ("kachra", 1)], {"kabadi": 0.3, "kachra": 0.6}) == "kachra"
    assert decide.pick([("kabadi", 2), ("kachra", 1)], {"kabadi": 0.3, "kachra": 0.6}) == "kabadi"
    assert decide.pick([], {"kabadi": 0.3, "other": 0.1}) == "other"


def test_all_languages_have_everything():
    assert set(tasks.WAIT) == set(tasks.VOICES) == set(tasks.NAMES) == set(sarvam.LANGUAGES)


def test_the_page_knows_every_seller():
    page = (ROOT / "public/sellers.js").read_text(encoding="utf-8")
    for key, v in VENDORS.items():
        assert f"{key}: {{" in page and v["name"] in page, key
    for lang, line in tasks.WAIT.items():
        assert f"{lang}: {{" in page, lang


def test_recorded_street_is_complete():
    street = json.loads((ROOT / "public/clips/street.json").read_text(encoding="utf-8"))
    assert {c["who"] for c in street if c["sure"]} >= {"kabadi", "sabzi"}
