"""Recognize requests to propose ending a workout in a supervised reply turn."""

import re


FINISH_PHRASES = (
    "i'm done", "i'm finished", "i'm leaving", "i'm calling it",
    "i'm done for today", "that's it for me", "that's enough for today",
    "let's call it a day", "let's wrap up", "let's stop here",
    "end the workout", "finish the workout", "stop the workout",
    "close this session", "end this session", "we can finish now",
)
FINISH_QUESTION = "Did you want to finish your workout?"
FINISH_YES = {"yes", "yes please", "yes finish my workout", "yes end the workout"}
FINISH_NO = {"no", "no thanks", "no thank you", "no keep going", "keep going", "don't finish"}
FILLER = {"ah", "er", "uh", "um", "hmm"}
WORDS = re.compile(r"[a-z]+(?:'[a-z]+)?|[0-9]+")
NEGATED = re.compile(r"\b(?:no|not|never|don't|dont|can't|won't|cannot|shouldn't|without)\b")
REPORTED = re.compile(r"""["“”‘]|(?<![a-z])'|'(?![a-z])|\b(?:say|said|saying|says|quote|quoted|repeat|repeated|echo|coach asked|coach told)\b""")
AMBIGUOUS = re.compile(r"\b(?:if|whether|maybe|probably|almost|soon|later|after|when|then|yet|instead)\b")
PARTIAL = re.compile(r"\b(?:set|sets|rep|reps|repetition|repetitions|round|rounds)\b")


def words(text):
    return WORDS.findall(text.casefold().replace("’", "'"))


def approval(text):
    """Accept a clear standalone answer to an already acknowledged question."""
    answer = " ".join(words(text))
    if REPORTED.search(text.casefold()):
        return None
    if answer in FINISH_YES:
        return True
    if answer in FINISH_NO:
        return False
    return None


def requests_finish(text):
    """A match can request confirmation. It cannot authorize completion."""
    text = text.casefold().replace("’", "'")
    if REPORTED.search(text) or "?" in text or len(text) > 160:
        return False
    if NEGATED.search(text):
        return False
    for clause in re.split(r"[.!]+", text):
        tokens = []
        for word in words(clause):
            if word not in FILLER and (not tokens or word != tokens[-1]):
                tokens.append(word)
        normalized = " ".join(tokens)
        if AMBIGUOUS.search(normalized) or PARTIAL.search(normalized):
            continue
        if re.search(r"\b(?:i am|i'm) (?:done|finished) (?:with|doing|talking)\b", normalized):
            continue
        line = f" {normalized} "
        if any(f" {phrase} " in line for phrase in FINISH_PHRASES):
            return True
    return False
