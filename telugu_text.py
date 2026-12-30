"""Spell out digits as Telugu words before synthesis.

VoiceStudio only converts numbers for a vetted list of languages, and Telugu is
not on it, so digits would otherwise be read however the model guesses.
"""
import re
import unicodedata

ONES = (
    "సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది పది పదకొండు పన్నెండు "
    "పదమూడు పద్నాలుగు పదిహేను పదహారు పదిహేడు పద్దెనిమిది పంతొమ్మిది"
).split()
TENS = "_ _ ఇరవై ముప్పై నలభై యాభై అరవై డెబ్బై ఎనభై తొంభై".split()
# value, exactly one, one + remainder, plural, plural + remainder
SCALES = (
    (10_000_000, "కోటి", "కోటి", "కోట్లు", "కోట్ల"),
    (100_000, "లక్ష", "లక్షా", "లక్షలు", "లక్షల"),
    (1_000, "వెయ్యి", "వెయ్యి", "వేలు", "వేల"),
    (100, "వంద", "నూట", "వందలు", "వందల"),
)
COUNTED = re.compile(r"\s+(?:రూపాయ|మంది|శాతం|కిలో|మీటర్|రోజు|గంట|నిమిష|సంవత్సర|సార్లు)")
NUMBER = r"\d+(?:,\d+)*(?:\.\d+)?"


def number_to_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        tens, rest = divmod(n, 10)
        return TENS[tens] + (f" {ONES[rest]}" if rest else "")
    for value, one, one_more, many, many_more in SCALES:
        if n >= value:
            count, rest = divmod(n, value)
            if count == 1:
                head = one_more if rest else one
            else:
                head = f"{number_to_words(count)} {many_more if rest else many}"
            return head + (f" {number_to_words(rest)}" if rest else "")
    raise AssertionError(n)


def _digits(s: str) -> str:
    return " ".join(ONES[int(c)] for c in s)


def _spell(token: str) -> str:
    whole, _, fraction = token.partition(".")
    plain = whole.replace(",", "")
    # Phone numbers, OTPs and codes: long ungrouped runs or a leading zero.
    if ("," not in whole and len(plain) >= 9) or (len(plain) > 1 and plain[0] == "0"):
        words = _digits(plain)
    else:
        words = number_to_words(int(plain))
    return words + (f" పాయింట్ {_digits(fraction)}" if fraction else "")


def _in_sentence(m: re.Match) -> str:
    words = _spell(m[0])
    # A round number takes its linking form before a counted noun: ఐదు వందల రూపాయలు.
    if COUNTED.match(m.string, m.end()):
        words = re.sub("(వంద|వే|లక్ష)లు$", r"\1ల", words)
        words = re.sub("కోట్లు$", "కోట్ల", words)
    return words


def _ordinal(m: re.Match) -> str:
    # ఐదు + వ -> ఐదవ, ఒకటి + వ -> ఒకటవ
    return re.sub("[ుి]$", "", _spell(m[1])) + "వ"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[౦-౯]", lambda m: str(ord(m[0]) - ord("౦")), text)
    text = re.sub(rf"(?:₹|\bRs\.?)\s*({NUMBER})", r"\1 రూపాయలు", text)
    text = re.sub(rf"({NUMBER})\s*%", r"\1 శాతం", text)
    text = re.sub(r"\b(\d{1,2}):(\d{2})\b",
                  lambda m: m[1] if m[2] == "00" else f"{m[1]} {int(m[2])}", text)
    text = re.sub(rf"({NUMBER})వ(?![\u0C00-\u0C7F])", _ordinal, text)
    return re.sub(NUMBER, _in_sentence, text)
