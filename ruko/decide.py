"""From a few seconds of street sound to "that is the kabadiwala"."""
from . import sarvam
from .vendors import plain, spot

SURE = 0.55         # stop him now
MAYBE = 0.3         # wait: sellers call more than once


def pick(words, chances):
    """Who it is. The goods he named come first, Prism settles ties and calls with no known word in them."""
    best = [k for k, n in words if n == words[0][1]]
    if best:
        return max(best, key=lambda k: chances.get(k, 0))
    top = max(chances, key=chances.get)
    return top if chances[top] >= 0.45 else "other"


async def understand(text, judge=None):
    """What Saaras wrote -> who is calling and how sure we are."""
    words = spot(text)
    if not words and len(plain(text).replace(" ", "")) < 4:      # a cough, a horn, half a word
        return {"heard": text, "who": None, "chance": 0.0, "sure": False}
    chance, chances = await (judge or sarvam.judge)(text)
    who = pick(words, chances)
    return {"heard": text, "who": who if chance >= MAYBE else None, "chance": round(chance, 2), "sure": chance >= SURE}


async def listen(wav, lang="hi"):
    return await understand(await sarvam.hear(wav, lang))
