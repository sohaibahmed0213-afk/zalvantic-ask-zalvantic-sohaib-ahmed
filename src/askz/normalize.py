"""Roman Urdu query normalisation.

Roman Urdu has no fixed spelling: "kya", "kia" and "kiya" are the same word. We shorten stretched
letters ("kyaaa" -> "kya") and map common spelling variants to one form. English questions are left alone.
"""

import re

# variant -> canonical spelling
VARIANTS = {
    "kia": "kya", "kiya": "kya", "kyaa": "kya", "kiaa": "kya",
    "hy": "hai", "hae": "hai", "hay": "hai", "hei": "hai",
    "hen": "hain", "hayn": "hain", "hyn": "hain",
    "kaa": "ka", "kee": "ki", "kay": "ke",
    "mai": "mein", "mei": "mein", "mey": "mein",
    "kitnaa": "kitna", "kitnee": "kitni", "kitnay": "kitne",
    "kaisay": "kaise", "kese": "kaise", "kesay": "kaise", "kaisey": "kaise",
    "kub": "kab", "kahaan": "kahan", "kahn": "kahan", "kaha": "kahan",
    "kaun": "kon", "kaon": "kon", "koun": "kon",
    "kyon": "kyun", "kiun": "kyun", "kyu": "kyun", "kion": "kyun",
    "ap": "aap", "apka": "aapka", "apki": "aapki", "apke": "aapke",
    "sy": "se", "say": "se", "sey": "se",
    "hogaa": "hoga", "hotaa": "hota", "hotee": "hoti", "hotay": "hote",
    "kartay": "karte", "krte": "karte", "krta": "karta", "krti": "karti", "krna": "karna",
    "kr": "kar",
    "chahiyay": "chahiye", "chahye": "chahiye", "chaiye": "chahiye", "chahiay": "chahiye",
    "btao": "batao", "bataen": "batao", "batayen": "batao", "batain": "batao",
    "mujhy": "mujhe", "mujhay": "mujhe", "mjhe": "mujhe",
    "hmara": "hamara", "hmari": "hamari", "hmary": "hamare", "hamary": "hamare",
    "ziada": "zyada", "zyda": "zyada", "zyadah": "zyada",
    "skta": "sakta", "skti": "sakti", "skte": "sakte", "sakty": "sakte",
    "nhi": "nahi", "nahin": "nahi", "nai": "nahi",
}

# Words that show a question is Roman Urdu (canonical spellings).
STRONG_MARKERS = {"kya", "hai", "hain", "nahi", "kitna", "kitni", "kitne", "kaise", "chahiye",
                  "batao", "mujhe", "kyun", "kahan", "aapka", "aapki", "aapke", "hamari", "hamare"}
WEAK_MARKERS = {"ka", "ki", "ke", "ko", "se", "mein", "aap", "hum", "kab", "kon", "kar", "karna",
                "karte", "hoga", "hota", "hoti", "sakta", "sakte", "ek", "bhi", "par", "tak", "lagta"}


def _clean_tokens(text):
    tokens = re.findall(r"\w+", text.lower())
    return [re.sub(r"(.)\1{2,}", r"\1", token) for token in tokens]  # kyaaa -> kya


def looks_like_roman_urdu(text):
    """True when the text has at least one strong Roman Urdu word or two weaker ones."""
    tokens = [VARIANTS.get(token, token) for token in _clean_tokens(text)]
    strong = sum(1 for token in tokens if token in STRONG_MARKERS)
    weak = sum(1 for token in tokens if token in WEAK_MARKERS)
    return strong >= 1 or weak >= 2


def normalize_query(text):
    """Return the text ready for search. Only Roman Urdu questions are changed.

    Only misspelt words are rewritten. Case and punctuation stay as the user typed them: the first
    version also lowercased and removed punctuation, and that made recall@5 worse (0.83 -> 0.67).
    """
    if not looks_like_roman_urdu(text):
        return " ".join(text.split())

    def fix(match):
        word = match.group()
        short = re.sub(r"(.)\1{2,}", r"\1", word.lower())  # kyaaa -> kya
        fixed = VARIANTS.get(short, short if short != word.lower() else word)
        return fixed

    return " ".join(re.sub(r"\w+", fix, text).split())