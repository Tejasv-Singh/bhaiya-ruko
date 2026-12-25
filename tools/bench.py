"""How often does it stop the right seller? Fills in the table in README.md.

    python tools/bench.py                        computer voices, made to sound like a street
    python tools/bench.py --folder recordings    your own recordings, named like kabadi_una1.m4a or nobody_tv.m4a

Answers from Sarvam are kept in .cache, so running it again costs nothing for clips it has heard before.
"""
import argparse
import asyncio
import csv
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ruko import decide, sarvam
from ruko.vendors import VENDORS
from tools import street

CLEAN = ROOT / ".cache" / "clean"
WAYS = {        # name: (sung, through a loudspeaker, decibels above the street)
    "Sung, a little louder than the traffic": (1, 0, 5),
    "Cart loudspeaker, a little louder than the traffic": (0, 1, 5),
    "Sung, only as loud as the traffic": (1, 0, 0)}
KEPT = ROOT / ".cache" / "answers.json"
kept = json.loads(KEPT.read_text(encoding="utf-8")) if KEPT.exists() else {}


def rows_of(file):
    return list(csv.DictReader(open(ROOT / "tests" / file, encoding="utf-8"), delimiter="\t"))


async def voices(rows):
    CLEAN.mkdir(parents=True, exist_ok=True)

    def make(r):
        async def job():
            (CLEAN / f"{r['id']}.wav").write_bytes(await sarvam.speak(r["text"], r["voice"], sarvam.LANGUAGES[r["lang"]], 0.9, 16000, "wav"))
        return job
    for e in await sarvam.gather([make(r) for r in rows if not (CLEAN / f"{r['id']}.wav").exists()]):
        if e:
            raise e
    return {r["id"]: street.read((CLEAN / f"{r['id']}.wav").read_bytes()) for r in rows}


async def answers(clips):
    """[(wav, lang)] -> what the app decides for each, through the same code as the app"""
    def job(wav, lang):
        async def run():
            key = f"{hashlib.sha1(wav).hexdigest()} {lang}"
            if key not in kept:
                kept[key] = await sarvam.hear(wav, lang)
            rule = hashlib.sha1((kept[key] + json.dumps([sarvam.CALLING, sarvam.WHO])).encode()).hexdigest()

            async def judge(text):
                if rule not in kept:
                    kept[rule] = await sarvam.judge(text)
                return kept[rule]
            return await decide.understand(kept[key], judge)
        return run
    out = await sarvam.gather([job(w, l) for w, l in clips], 6)
    KEPT.write_text(json.dumps(kept, ensure_ascii=False), encoding="utf-8")
    failed = [a for a in out if isinstance(a, Exception)]
    if failed:
        print(len(failed), "clips failed, for example:", failed[0])
    return [None if isinstance(a, Exception) else a for a in out]


def stopped(tries):
    """The app's rule over several calls: one sure answer, or two half-sure ones for the same seller. "other" never stops anyone."""
    half = []
    for a in tries:
        if not a or a["who"] in (None, "other"):
            continue
        if a["sure"]:
            return a["who"]
        else:
            if a["who"] in half:
                return a["who"]
            half.append(a["who"])
    return None


def sung(name, clean, seed):
    """Praat never sings the same way twice, so each version is kept. Otherwise no answer could be reused."""
    f = ROOT / ".cache" / "sung" / f"{name}_{seed}.wav"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(street.write(street.cry(clean, seed)))
    return street.read(f.read_bytes())


def share(n, of):
    return f"{n} of {of} ({int(100 * n / of)}%)" if of else "none"


async def simulated():
    rows = rows_of("fresh.tsv")
    clean = await voices(rows)
    sellers, people = [r for r in rows if r["who"] != "nobody"], [r for r in rows if r["who"] == "nobody"]
    others = [clean[r["id"]] for r in people]
    clips, where = [], []
    for w, (singing, box, db) in enumerate(WAYS.values()):
        for n, r in enumerate(sellers):
            for turn in range(3):       # he calls three times on his way past
                seed = 1000 * w + 10 * n + turn
                x = sung(r["id"], clean[r["id"]], seed) if singing else clean[r["id"]]
                x = street.far(street.speaker(x) if box else x, seed)
                noise = street.traffic(len(x) / street.RATE + 1, seed, [others[seed % len(others)]])
                clips.append((street.write(street.mix(x, noise, db)), r["lang"]))
                where.append((w, n, turn))
    for n, r in enumerate(people):
        x = street.far(clean[r["id"]], n)
        clips.append((street.write(street.mix(x, street.traffic(len(x) / street.RATE + 1, 7000 + n), 8)), "hi"))
        where.append((None, n, 0))
    print(len(clips), "clips", flush=True)
    got = dict(zip(where, await answers(clips)))

    table, detail = [], []
    for w, way in enumerate(WAYS):
        for hindi in (True, False):
            group = [(n, r) for n, r in enumerate(sellers) if (r["lang"] == "hi") == hindi]
            first = sum(stopped([got[w, n, 0]]) == r["who"] for n, r in group)
            three = [stopped([got[w, n, t] for t in range(3)]) for n, r in group]
            right, wrong = sum(a == r["who"] for a, (_, r) in zip(three, group)), sum(a not in (None, r["who"]) for a, (_, r) in zip(three, group))
            table.append([way, "Hindi" if hindi else "7 other languages", share(first, len(group)), share(right, len(group)), str(wrong)])
            detail += [{"way": way, "id": r["id"], "who": r["who"], "said": r["text"], "calls": [got[w, n, t] for t in range(3)], "stopped": a} for a, (n, r) in zip(three, group)]
    talk = [got[None, n, 0] for n in range(len(people))]
    false = sum(stopped([a]) is not None for a in talk)
    detail += [{"way": "people talking", "id": r["id"], "who": "nobody", "said": r["text"], "calls": [a], "stopped": stopped([a])} for a, r in zip(talk, people)]
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "simulated.json").write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding="utf-8")
    return ["How he calls | Language | Stopped the right seller on his first call | Within three calls | Stopped as someone else"] + [" | ".join(r) for r in table], \
        f"People talking near the window, some of them about sellers: it stayed quiet for {len(people) - false} of {len(people)} sentences."


async def folder(path):
    import miniaudio
    files = sorted(f for f in pathlib.Path(path).iterdir() if f.suffix.lower() in (".wav", ".mp3", ".m4a", ".ogg", ".opus", ".flac"))
    clips = []
    for f in files:
        try:
            d = miniaudio.decode_file(str(f), miniaudio.SampleFormat.FLOAT32, 1, street.RATE)
        except miniaudio.DecodeError:
            sys.exit(f"{f.name}: save it as wav or mp3 first")
        import numpy as np
        clips.append((street.write(np.array(d.samples, np.float32)[: 25 * street.RATE]), "hi"))
    got, right = await answers(clips), 0
    for f, a in zip(files, got):
        want = re.split(r"[_\-\d. ]", f.stem.lower())[0]
        if want not in VENDORS and want != "nobody":
            sys.exit(f"{f.name}: start the name with one of {', '.join(VENDORS)}, or nobody")
        ok = bool(a) and (not a["sure"] if want == "nobody" else a["sure"] and a["who"] == want)
        right += ok
        print("ok   " if ok else "WRONG", f.name, a and a["who"], a and a["chance"], a and a["heard"][:80])
    return f"Real recordings: right for {share(right, len(files))}."


def into_readme(mark, text):
    f = ROOT / "README.md"
    old = f.read_text(encoding="utf-8")
    start, end = f"<!-- {mark} start -->", f"<!-- {mark} end -->"
    if start in old:
        f.write_text(old[: old.index(start) + len(start)] + "\n" + text + "\n" + old[old.index(end):], encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("--folder")
    ask = ask.parse_args()
    if ask.folder:
        line = asyncio.run(folder(ask.folder))
        print(line)
        into_readme("real", line)
    else:
        lines, talk = asyncio.run(simulated())
        table = "\n".join(["| " + lines[0] + " |", "|" + "---|" * (lines[0].count("|") + 1)] + [f"| {x} |" for x in lines[1:]])
        print(table, "\n\n", talk)
        into_readme("simulated", table + "\n\n" + talk)
