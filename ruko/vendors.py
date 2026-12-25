"""Who walks past an Indian window, and the words they shout.

Each vendor has an English name, the name people use, and words from real street calls in several languages.
`spot` finds those words in what Saaras heard. They are not sent to Saaras as key terms: in our tests it then
"heard" the key terms themselves in traffic noise (see README, What we learned).
"""
import re
import unicodedata

VENDORS = {
    "kabadi": {
        "name": "Kabadiwala", "hindi": "कबाड़ी वाले", "does": "buys scrap: old paper, old iron, plastic, bottles, broken fridges",
        "words": {
            "hi": "कबाड़ी कबाड़ कबाड़ीवाला कबाड़ीवाले रद्दी भंगार लोहा टीन टप्पर पुराना_पेपर पुराना_लोहा पुराना_फ्रिज पुराना_कूलर पुरानी_बैटरी पुराने_अखबार",
            "mr": "भंगार रद्दी लोखंड", "gu": "ભંગાર પસ્તી કબાડી લોખંડ", "pa": "ਕਬਾੜੀਆ ਕਬਾੜ ਰੱਦੀ", "bn": "পুরানো_কাগজ লোহা_ভাঙা ভাঙাচোরা কাগজ_বিক্রি",
            "kn": "ಹಳೆ_ಪೇಪರ್ ಹಳೆ_ಕಬ್ಬಿಣ ಹಳೇ_ಪೇಪರ್ ಗುಜರಿ", "ta": "பழைய_பேப்பர் பழைய_இரும்பு இரும்பு", "te": "పాత_పేపర్ పాత_ఇనుము ఇనుప_సామాన్లు",
            "en": "kabadi kabaadi kabadiwala raddi scrap old_paper"}},
    "sabzi": {
        "name": "Sabziwala", "hindi": "सब्ज़ी वाले", "does": "sells vegetables",
        "words": {
            "hi": "सब्ज़ी सब्जी सब्ज़ीवाला आलू प्याज़ टमाटर गोभी पालक मटर मेथी धनिया मिर्ची लौकी भिंडी मूली गाजर",
            "mr": "भाजी मेथी कोथिंबीर बटाटे कांदे", "gu": "શાકભાજી બટાકા ડુંગળી ટામેટા", "pa": "ਸਬਜ਼ੀ ਆਲੂ ਪਿਆਜ਼", "bn": "সবজি আলু পটল শাক",
            "kn": "ತರಕಾರಿ ಸೊಪ್ಪು ಟೊಮ್ಯಾಟೊ ಈರುಳ್ಳಿ", "ta": "காய்கறி கீரை தக்காளி வெங்காயம்", "te": "కూరగాయలు ఆకుకూరలు టమాటా ఉల్లిపాయలు",
            "en": "sabzi sabji aloo pyaaz tamatar vegetables"}},
    "phal": {
        "name": "Fruit seller", "hindi": "फल वाले", "does": "sells fruit",
        "words": {
            "hi": "फल केले केला संतरे संतरा सेब अमरूद पपीता अंगूर अनार नारंगी", "mr": "केळी सफरचंद", "gu": "કેળા સફરજન", "pa": "ਕੇਲੇ ਸੇਬ",
            "bn": "কলা আপেল কমলা", "kn": "ಬಾಳೆಹಣ್ಣು ಹಣ್ಣು", "ta": "வாழைப்பழம் பழம்", "te": "అరటిపండ్లు పండ్లు", "en": "kele santre fruit"}},
    "kachra": {
        "name": "Garbage truck", "hindi": "कचरा गाड़ी वाले", "does": "is the city garbage truck asking people to bring out their waste",
        "words": {
            "hi": "कचरा कूड़ा कूड़े कचरे_वाली_गाड़ी कूड़े_वाली_गाड़ी सूखा_कचरा गीला_कचरा", "mr": "घंटागाडी कचरा", "gu": "કચરો કચરાની_ગાડી",
            "pa": "ਕੂੜਾ ਕੂੜੇ", "bn": "ময়লা ময়লার_গাড়ি", "kn": "ಕಸ ಕಸದ_ಗಾಡಿ", "ta": "குப்பை குப்பை_வண்டி", "te": "చెత్త చెత్త_బండి",
            "en": "kachra kooda garbage"}},
    "doodh": {
        "name": "Milkman", "hindi": "दूध वाले", "does": "sells milk, curd and paneer",
        "words": {
            "hi": "दूध दही पनीर दूधवाला छाछ", "mr": "दूध ताक", "gu": "દૂધ છાશ", "pa": "ਦੁੱਧ ਦਹੀਂ", "bn": "দুধ দই", "kn": "ಹಾಲು ಮೊಸರು",
            "ta": "பால் தயிர்", "te": "పాలు పెరుగు", "en": "doodh milk"}},
    "machhi": {
        "name": "Fish seller", "hindi": "मछली वाले", "does": "sells fish",
        "words": {
            "hi": "मछली मच्छी", "mr": "मासे मासळी", "gu": "માછલી", "pa": "ਮੱਛੀ", "bn": "মাছ ইলিশ রুই", "kn": "ಮೀನು", "ta": "மீன்", "te": "చేపలు చేప",
            "en": "machhi fish"}},
    "phool": {
        "name": "Flower seller", "hindi": "फूल वाले", "does": "sells flowers and garlands",
        "words": {
            "hi": "फूल गेंदा गेंदे माला गजरा", "mr": "फुले फुलं", "gu": "ફૂલ", "pa": "ਫੁੱਲ", "bn": "ফুল মালা", "kn": "ಹೂವು ಹೂ ಮಲ್ಲಿಗೆ", "ta": "பூ மல்லிகை மல்லி",
            "te": "పూలు మల్లెపూలు", "en": "phool flowers"}},
    "kulfi": {
        "name": "Kulfi and ice cream", "hindi": "कुल्फ़ी वाले", "does": "sells kulfi and ice cream",
        "words": {
            "hi": "कुल्फी कुल्फ़ी आइसक्रीम बर्फ मलाई_बर्फ", "mr": "कुल्फी", "gu": "કુલ્ફી", "pa": "ਕੁਲਫ਼ੀ", "bn": "কুলফি আইসক্রিম", "kn": "ಐಸ್ಕ್ರೀಮ್ ಕುಲ್ಫಿ",
            "ta": "குல்ஃபி ஐஸ்", "te": "కుల్ఫీ ఐస్క్రీమ్", "en": "kulfi ice_cream"}},
    "chaat": {
        "name": "Snack cart", "hindi": "मूंगफली वाले", "does": "sells peanuts, gajak, golgappe, chaat and other snacks",
        "words": {
            "hi": "मूंगफली गजक रेवड़ी गोलगप्पे पानी_पूरी चाट भेलपुरी समोसे चना_जोर भुट्टा भुट्टे", "mr": "शेंगदाणे वडापाव", "gu": "સીંગ",
            "pa": "ਮੂੰਗਫਲੀ", "bn": "ঝালমুড়ি ফুচকা বাদাম", "kn": "ಕಡಲೆಕಾಯಿ ಇಡ್ಲಿ", "ta": "சுண்டல் இட்லி", "te": "మిర్చి_బజ్జీ ఇడ్లీ", "en": "moongfali gajak golgappe"}},
    "dhaar": {
        "name": "Knife sharpener", "hindi": "चाकू तेज़ करने वाले", "does": "sharpens knives and scissors",
        "words": {
            "hi": "चाकू छुरी कैंची धार", "mr": "चाकू_सुरी धार", "gu": "ચપ્પુ ધાર", "pa": "ਚਾਕੂ ਛੁਰੀਆਂ", "bn": "ছুরি_কাঁচি শিল_কাটাও শান",
            "kn": "ಚಾಕು ಸಾಣೆ", "ta": "கத்தி சாணை", "te": "కత్తులు సాన", "en": "chaku chhuri knife"}},
    "repair": {
        "name": "Cooker and stove repair", "hindi": "कुकर ठीक करने वाले", "does": "repairs pressure cookers, gas stoves, mixers and umbrellas",
        "words": {
            "hi": "कुकर चूल्हा मिक्सी रिपेयर मरम्मत छाता ठीक_करा", "mr": "कुकर दुरुस्त", "gu": "કુકર રિપેર", "pa": "ਕੁੱਕਰ ਚੁੱਲ੍ਹਾ", "bn": "কুকার সারাই ছাতা",
            "kn": "ಕುಕ್ಕರ್ ರಿಪೇರಿ", "ta": "குக்கர் ரிப்பேர்", "te": "కుక్కర్ రిపేరు", "en": "cooker repair chulha"}},
    "razai": {
        "name": "Quilts and mattresses", "hindi": "रज़ाई वाले", "does": "makes and refills quilts, pillows and mattresses, sells blankets",
        "words": {
            "hi": "रज़ाई रजाई गद्दे गद्दा कंबल तकिया रुई धुनाई", "mr": "गादी कंबल", "gu": "રજાઈ ગાદલા", "pa": "ਰਜਾਈ ਕੰਬਲ", "bn": "লেপ তোশক কম্বল",
            "kn": "ಹಾಸಿಗೆ ಕಂಬಳಿ", "ta": "மெத்தை போர்வை", "te": "దుప్పట్లు పరుపు", "en": "razai kambal gadda"}},
    "bartan": {
        "name": "Bartanwala", "hindi": "बर्तन वाले", "does": "gives steel utensils in exchange for old clothes, or sells utensils and buckets",
        "words": {
            "hi": "बर्तन पुराने_कपड़े स्टील बाल्टी झाड़ू पोछा", "mr": "भांडी जुने_कपडे", "gu": "વાસણ", "pa": "ਭਾਂਡੇ", "bn": "বাসন স্টিলের", "kn": "ಪಾತ್ರೆ",
            "ta": "பாத்திரம்", "te": "గిన్నెలు స్టీలు", "en": "bartan steel"}},
    "kapda": {
        "name": "Clothes seller", "hindi": "कपड़े वाले", "does": "sells saris, suits, bedsheets and other cloth",
        "words": {
            "hi": "साड़ी साड़ियाँ चादर चादरें सूट", "mr": "साड्या चादर", "gu": "સાડી ચાદર", "pa": "ਸੂਟ ਚਾਦਰਾਂ", "bn": "শাড়ি চাদর", "kn": "ಸೀರೆ",
            "ta": "சேலை புடவை", "te": "చీరలు", "en": "saree chadar"}},
}

def plain(text):
    """Lower case, no nukta, no joiners, one kind of space, so ज़ and ज match."""
    text = unicodedata.normalize("NFD", text.lower())
    text = re.sub("[\u093c\u09bc\u0a3c\u0abc\u200b-\u200d]", "", text)
    text = unicodedata.normalize("NFC", text)
    return re.sub(r"[^\w\u0900-\u0d7f]+", " ", text).strip()


_WORDS = [(key, plain(w.replace("_", " "))) for key, v in VENDORS.items() for ws in v["words"].values() for w in ws.split()]


def spot(text):
    """Vendors whose words are in the text, most words first: [("sabzi", 3), ("phal", 1)]"""
    said = f" {plain(text)} "
    found = {}
    for key, word in _WORDS:
        # Long words may carry an ending (कबाड़ी, कबाड़ीवाला). Short ones must stand alone, or "पू" would match everything.
        if f" {word} " in said or (len(word) >= 5 and f" {word}" in said):
            found.setdefault(key, set()).add(word[:4])      # कबाड़ and कबाड़ी are one word, not two
    return sorted(((k, len(v)) for k, v in found.items()), key=lambda p: -p[1])
