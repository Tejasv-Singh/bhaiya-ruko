# Bhaiya, Ruko!

**Tell your phone what you need from the street. It waits at the window, hears the kabadiwala coming, and shouts "Bhaiya, ruko!" for you.**

![The lane outside, the shout, and the list of what you need](docs/screens.png)

**Try it: [bhaiya-ruko.vercel.app](https://bhaiya-ruko.vercel.app)**

**Demo video (2:28, with voiceover):** https://drive.google.com/file/d/1FOgk-HaGEIIkkIKYph1WT1sGsbAx4LBC/view?usp=sharing

The old newspapers have been in that corner for months. The kabadiwala walks past every week. You notice him when he is already three houses away.

Other reminders go off at a time or at a place. This one goes off when a *person* walks past. He needs no app for it. He already tells the whole street who he is.

## Judges, start here

1. Press **Play me a street**. It is a minute long and the app is really listening to it. A neighbour asks "did the kabadiwala come yesterday?" and the app stays quiet. Then the sabziwala calls, and it shouts.
2. Press **Start listening** and be the kabadiwala yourself: *"Kabaadi waala! Raddi, paper, lohaaa!"*
3. Type or say what you need, in any language: *"cooker ki seeti theek karani hai"*. Press **Hear the shout**.

## Results

Measured with [`tools/bench.py`](tools/bench.py) on 47 street calls that were written after the listening rules were set, and not used to tune them. Each one is spoken by a Sarvam voice, then stretched and sung, or played through a cheap loudspeaker, moved down the street, and mixed with engines, horns and another person talking.

<!-- simulated start -->
| How he calls | Language | Stopped the right seller on his first call | Within three calls | Stopped as someone else |
|---|---|---|---|---|
| Sung, a little louder than the traffic | Hindi | 26 of 28 (92%) | 28 of 28 (100%) | 0 |
| Sung, a little louder than the traffic | 7 other languages | 18 of 19 (94%) | 19 of 19 (100%) | 0 |
| Cart loudspeaker, a little louder than the traffic | Hindi | 28 of 28 (100%) | 28 of 28 (100%) | 0 |
| Cart loudspeaker, a little louder than the traffic | 7 other languages | 19 of 19 (100%) | 19 of 19 (100%) | 0 |
| Sung, only as loud as the traffic | Hindi | 23 of 28 (82%) | 26 of 28 (92%) | 2 |
| Sung, only as loud as the traffic | 7 other languages | 10 of 19 (52%) | 13 of 19 (68%) | 6 |

People talking near the window, some of them about sellers: it stayed quiet for 15 of 16 sentences.
<!-- simulated end -->

A second run moved these numbers by at most one call. The misses are almost all clips where the other person talking drowned the seller.

<!-- real start -->
Real recordings: none yet. The calls above are computer voices, so treat them as the best case.
<!-- real end -->

## Tried by people

- **A first-time user, no help (Dec 27):** my mom used the live site on a laptop with no explanation and got all the way to the shout on her own.
- **A simpler start page (Dec 27):** the first screen had too much on it. Now it has one big **Play me a street** button and two numbered steps (tell it what you need, then start listening), with the settings folded away.
- **Not yet:** a real street seller, and the phone at a real window with someone calling from the street.

## How it works

```
 street sound ──> gate on the phone ──> Saaras ──> Prism: is he calling out? who is he? ──> is he on your list?
                  nothing leaves the    writes it                                             │
                  phone unless a        down                                                  └─> Bulbul's shout, made earlier,
                  voice calls out                                                                 so it plays at once
```

| Sarvam product | What it does here | Code |
|---|---|---|
| **Saaras** (speech to text) | Writes down what someone shouted in the street, or what you said you need | [`hear`](ruko/sarvam.py) |
| **Sarvam Prism** (decisions) | Tells a seller calling out from people talking *about* a seller, and says who he is. Also throws out tasks nobody asked for | [`judge`, `check`](ruko/sarvam.py) |
| **Sarvam 105B** | Turns "purane akhbaar dene hain" into who to stop and what to shout | [`plan`](ruko/tasks.py) |
| **Bulbul** (text to speech) | Shouts it, in nine languages | [`speak`](ruko/sarvam.py) |

**The gate is ours.** [`public/gate.js`](public/gate.js) follows how loud the street usually is and opens for a lively voice above it. In a simulated lane it opened for all 58 calls in 20 minutes. In traffic with no sellers it sends about 3 minutes of sound an hour, so listening all day stays cheap and private.

**Sellers call more than once, and the app uses that.** When Prism is only half sure, the app waits. A second half-sure call for the same seller counts as sure.

**It does not hear itself.** The gate closes while the phone shouts.

## What we learned about Sarvam

- **Key terms made Saaras worse on noisy sound.** We gave it 39 words that sellers shout. In 19 Hindi calls sung over traffic, the seller's own words came through in 15 with key terms and in 17 without. In one clip it wrote down almost the whole list of key terms instead of what was said. We removed them.
- **Two small questions beat one big one.** A single Prism question ("who called, or nobody?") read "कल वो कबाड़ी वाला आया था क्या?" (did the kabadiwala come yesterday?) as the kabadiwala, at 89%. Asking "is someone calling out?" separately gives 11%.
- **105B adds tasks.** Asked about the weather, it wrote "stop the fruit seller, we want bananas". Two Prism questions about each task removed all such extras in our 24 test cases and kept every real one.

## Run it

**Windows:** double-click `run.bat`. It sets everything up, asks for your Sarvam key once and opens the app.

**Mac and Linux:**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # then put your key in it
python -m uvicorn main:app --port 8010
```

Open http://localhost:8010. You can get a key from [Indus](https://indus.sarvam.ai).

| To do this | Run this |
|---|---|
| Measure it with the simulated street | `measure.bat`, or `python tools/bench.py` |
| Measure it with your own recordings, named like `kabadi_una1.mp3` or `nobody_tv.mp3` | `python tools/bench.py --folder recordings` |
| Run the tests, free and without a key | `python -m pytest` and `node tests/gate.test.mjs` |
| Check that your key is not in the files | `python -m ruko.guard` |

## Put it online

Import the repo on [Vercel](https://vercel.com/new) and add `SARVAM_API_KEY` as an environment variable. Then change the `og:image` address in `public/index.html` to your own site, so the picture shows when people share the link. Phones only allow the microphone on `https` pages.

## What it can't do yet

- It has not met enough real sellers. Some calls are so stretched that even people know them only by their tune.
- When a seller is no louder than the traffic and someone else is talking, it misses more of them.
- The page has to stay open, with the screen on. An old phone on a charger is the best use of it.
- "Tell my own phone" uses [ntfy](https://ntfy.sh). Anyone who has your link can read those pings.
- The daily limit that protects the credits is kept in memory, so every server copy counts separately.

## Privacy

Sound leaves the phone only when a voice calls out. It goes to Sarvam to be understood and is not saved. The app keeps who passed and when, on the phone itself. Neighbours who are heard talking are not kept in any form.

## Credits

Fonts: Yatra One and Hind, both under the SIL Open Font License. All pictures and street sounds are made by code in this repo. Made for the Sarvam Year-End Hackathon, December 2026.
