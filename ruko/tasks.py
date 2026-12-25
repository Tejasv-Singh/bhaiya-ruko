"""What you need from the street, in your own words -> who to stop and what to shout to him."""
from . import sarvam
from .vendors import VENDORS

# Two loud voices for each language Bulbul can shout in. The first is a man, the second a woman where there is one.
VOICES = {
    "hi": ("aditya_hi_sales", "roopa_hi_market"), "mr": ("nilesh_mr_conversation", "rupali_mr_stories"),
    "gu": ("bhavik_gu_conversation", "pooja_gu_customer"), "pa": ("anand_pa_customer", "anand_pa_conversation"),
    "bn": ("arnab_bn_conversation", "roopa_bn_conversational"), "kn": ("chetan_kn_conversation", "chaitra_kn_conversation"),
    "ta": ("aravind_ta_ads", "vijay_ta_narration"), "te": ("tarun_te_narration", "kavitha_te_conversation"),
    "en": ("nachiket_en_ads", "sanchita_en_market")}
NAMES = {"hi": "Hindi", "mr": "Marathi", "gu": "Gujarati", "pa": "Punjabi", "bn": "Bengali", "kn": "Kannada", "ta": "Tamil",
         "te": "Telugu", "en": "simple Indian English"}
LONGEST = 160

SYSTEM = """You help a phone that waits at the window of an Indian home. The person at home says what they need from sellers who pass in the street. Write one task for each seller they need.

who: which seller to stop. {vendors}
what: the need in 2 to 5 plain English words.
line: what the phone shouts down from the window, in {language}, in its own script. First call him by his trade, the way people do from a balcony, and ask him to wait. Then say what is needed{home}. Short words, at most 16 of them, numbers as words. Be polite.
means: the line in English.

Mind who gives and who takes. The kabadiwala and the garbage truck TAKE things from the home, so say "we have old newspapers to give". The others SELL or REPAIR, so say "we want tomatoes" or "we have a cooker to repair".
He is outside at that very moment, so never say when: no "today" or "tomorrow".
Only what the person said. Never add goods, sellers or reasons they did not mention. If they mention needs for two different sellers, write two tasks. If the message is not something a passing street seller can do, or it is rude, return no tasks.

Examples, with the line in Hindi. {own}
"akhbaar bechne hain" -> [{{"who": "kabadi", "what": "Old newspapers", "line": "कबाड़ी वाले भैया! ज़रा रुकिए! पुराने अख़बार देने हैं!", "means": "Kabadi brother! Please wait! We have old newspapers to give!"}}]
"chaku ki dhaar" -> [{{"who": "dhaar", "what": "Knives to sharpen", "line": "चाकू तेज़ करने वाले भैया! रुकिए! चाकू पर धार लगवानी है!", "means": "Knife brother! Please wait! We want our knives sharpened!"}}]
"do kilo pyaaz, aur kooda bhi dena hai" -> [{{"who": "sabzi", "what": "Two kilos of onions", "line": "सब्ज़ी वाले भैया! रुकिए! दो किलो प्याज़ चाहिए!", "means": "Sabzi brother! Please wait! We want two kilos of onions!"}}, {{"who": "kachra", "what": "Garbage to give", "line": "कचरा गाड़ी वाले भैया! रुकिए! कचरा देना है!", "means": "Garbage truck brother! Please wait! We have garbage to give!"}}]
"set an alarm for 7" -> []"""
OWN = """Write yours the way people speak {language} at home, with no Hindi words in it. People there call out like this: {opening}"""
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["tasks"],
    "properties": {"tasks": {"type": "array", "maxItems": 4, "items": {
        "type": "object", "additionalProperties": False, "required": ["who", "what", "line", "means"],
        "properties": {"who": {"type": "string", "enum": list(VENDORS)}, "what": {"type": "string"},
                       "line": {"type": "string"}, "means": {"type": "string"}}}}}}


# Shouted when you tap "Stop him" and have not said what you need.
WAIT = {
    "hi": "भैया! ओ भैया! रुको, रुको! आ रहे हैं!", "mr": "दादा! ओ दादा! थांबा, थांबा! आलोच!", "gu": "ભાઈ! ઓ ભાઈ! ઊભા રહો, ઊભા રહો! આવીએ છીએ!",
    "pa": "ਭਾਈ ਸਾਹਿਬ! ਰੁਕੋ, ਰੁਕੋ! ਆ ਰਹੇ ਹਾਂ!", "bn": "দাদা! ও দাদা! দাঁড়ান, দাঁড়ান! আসছি!", "kn": "ಅಣ್ಣಾ! ಸ್ವಲ್ಪ ನಿಲ್ಲಿ, ನಿಲ್ಲಿ! ಬರ್ತಾ ಇದ್ದೀವಿ!",
    "ta": "அண்ணா! கொஞ்சம் நில்லுங்க! இதோ வர்றோம்!", "te": "అన్నా! ఆగండి, ఆగండి! వస్తున్నాం!", "en": "Brother! Please wait! We are coming down!"}


async def plan(text, lang="hi", home=""):
    """"give the old papers to the kabadiwala" -> [{who, what, line, means}]"""
    system = SYSTEM.format(
        vendors="; ".join(f"{k}: {v['name']}, {v['does']}" for k, v in VENDORS.items()),
        language=NAMES.get(lang, "Hindi"), own="" if lang == "hi" else OWN.format(language=NAMES[lang], opening=WAIT[lang]), home=f", and say where he should stop: {home}" if home else "")
    got = await sarvam.think(system, text, SCHEMA, "tasks")
    tasks = []
    for t in got.get("tasks", [])[:4]:
        line = " ".join(str(t.get("line", "")).split())
        if t.get("who") in VENDORS and 4 <= len(line) <= LONGEST and t["who"] not in [x["who"] for x in tasks]:
            tasks.append({"who": t["who"], "what": str(t.get("what", ""))[:60], "line": line, "means": str(t.get("means", ""))[:200]})
    if not tasks:
        return []
    asked = await sarvam.check(text, [(t["who"], t["what"]) for t in tasks])
    return [t for t, chance in zip(tasks, asked) if chance >= 0.4]


async def shout(line, lang="hi", woman=False):
    return await sarvam.speak(line, VOICES.get(lang, VOICES["hi"])[bool(woman)], sarvam.LANGUAGES.get(lang, "hi-IN"), 1.05)
