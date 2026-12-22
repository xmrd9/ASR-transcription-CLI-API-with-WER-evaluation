"""Shared WER normalization for punctuation, case, and spoken/cardinal numerals."""
import re

SMALL = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
        "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
SCALES = {"thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000}
NUMBER_WORDS = set(SMALL) | set(TENS) | {"hundred"} | set(SCALES)
SCALE_WORDS = {"hundred"} | set(SCALES)


def _parse_number(run):
    # Spoken years such as "twenty twenty four" / "nineteen ninety nine".
    if len(run) >= 3 and run[0] in TENS and run[1] in TENS:
        tail = _parse_cardinal(run[1:])
        if 0 <= tail < 100:
            return TENS[run[0]] * 100 + tail
    return _parse_cardinal(run)


def _parse_cardinal(run):
    total = current = 0
    for word in run:
        if word in SMALL:
            current += SMALL[word]
        elif word in TENS:
            current += TENS[word]
        elif word == "hundred":
            current = max(current, 1) * 100
        elif word in SCALES:
            total += max(current, 1) * SCALES[word]
            current = 0
    return total + current


def tokens(text):
    raw = re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?|[a-z]+(?:'[a-z]+)?", str(text).lower())
    output = []
    i = 0
    while i < len(raw):
        token = raw[i]
        if token in NUMBER_WORDS:
            run = [token]
            i += 1
            while i < len(raw):
                if raw[i] in NUMBER_WORDS:
                    run.append(raw[i])
                    i += 1
                elif raw[i] == "and" and run[-1] in SCALE_WORDS and i + 1 < len(raw) and raw[i + 1] in NUMBER_WORDS:
                    i += 1  # Ignore the optional "and" in "one hundred and nine".
                else:
                    break
            output.append(str(_parse_number(run)))
        elif re.fullmatch(r"\d+(?:,\d{3})*(?:\.\d+)?", token):
            output.append(token.replace(",", ""))
            i += 1
        else:
            output.append(token)
            i += 1
    return output
