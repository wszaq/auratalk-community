"""Parse the English and Polish timer commands from the original voice router."""

import re
import unicodedata

MIN_SECONDS = 1
MAX_SECONDS = 86_400

_SMALL = (
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_NUMBERS = {word: value for value, word in enumerate(_SMALL)}
_NUMBERS.update({word: value * 10 for value, word in enumerate(_TENS, 2)})
for ten in _TENS:
    for unit in _SMALL[1:10]:
        _NUMBERS[f"{ten} {unit}"] = _NUMBERS[ten] + _NUMBERS[unit]
_NUMBERS.update({
    "jeden": 1, "dwa": 2, "dwie": 2, "trzy": 3, "cztery": 4,
    "piec": 5, "szesc": 6, "siedem": 7, "osiem": 8, "dziewiec": 9,
    "dziesiec": 10, "pietnascie": 15, "dwadziescia": 20,
    "trzydziesci": 30, "czterdziesci": 40, "piecdziesiat": 50,
    "szescdziesiat": 60, "siedemdziesiat": 70, "osiemdziesiat": 80,
    "dziewiecdziesiat": 90, "sto": 100,
})

_TIMER = re.compile(
    r"(?:(?:please |can you |could you )?set (?:a |the )?timer for|ustaw minutnik na)"
    r" ([a-z0-9 -]+) (minutes?|seconds?|minut[ay]?|sekund[ay]?)"
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower()).replace("ł", "l")
    return "".join(char for char in text if not unicodedata.combining(char)).strip().rstrip(".!?")


def timer_seconds(text: str) -> int | None:
    match = _TIMER.fullmatch(" ".join(normalize(text).split()))
    if match is None:
        return None
    count, unit = match.groups()
    if count.isdecimal() and len(count) <= 5:
        quantity = int(count)
    else:
        quantity = _NUMBERS.get(count.replace("-", " "))
    if quantity is None:
        return None
    duration = quantity * (60 if unit.startswith("minut") else 1)
    return duration if MIN_SECONDS <= duration <= MAX_SECONDS else None
