"""Story mode: turn a made-up scenario into knockouts using keyword matching (no AI).

Only WHERE it hits and HOW BAD matter. "A giant monster destroys Tokyo then heads for TSMC":
  1. Split the story at path words ("then", "heads for") into ordered stops.
  2. In each stop, find companies (names, nicknames) and places (countries, cities).
  3. Find the strongest action word in the stop ("destroys" = 100%); if there is none,
     reuse the previous stop's severity (or 50% for the first stop).
  4. Each later stop hits harder: severity x (1 + 0.2 x stop number), capped at 100%.
"""
import re


def _phrase_regex(phrase):
    # Word boundaries so "ase" doesn't match "base" and "tok" doesn't match "token".
    return re.compile(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])")


def _find(text, phrases):
    """Find phrases in text, longest first; a matched span is masked so shorter phrases
    inside it (e.g. 'samsung' inside 'samsung foundry') don't match again."""
    found = []
    for phrase in sorted(phrases, key=len, reverse=True):
        for m in _phrase_regex(phrase).finditer(text):
            found.append((m.start(), phrase))
            text = text[:m.start()] + " " * len(phrase) + text[m.end():]
    return [p for _, p in sorted(found)], text


def _company_lookup(kw):
    """phrase -> set of company ids (one phrase can point to several, e.g. 'samsung')."""
    lookup = {}
    for cid, names in kw["company_names"].items():
        for n in names:
            lookup.setdefault(n, set()).add(cid)
    return lookup


def _place_lookup(kw):
    """phrase -> list of countries ('tokyo' -> Japan, 'asia' -> four countries)."""
    lookup = {}
    for country, words in kw["places"].items():
        if country == "_regions":
            continue
        for w in words:
            lookup[w] = [country]
    for region, countries in kw["places"]["_regions"].items():
        lookup[region] = countries
    return lookup


def split_stops(text, kw):
    pattern = "|".join(re.escape(p) for p in sorted(kw["path_words"], key=len, reverse=True))
    parts = re.split(r"(?<![a-z])(?:" + pattern + r")(?![a-z])", text)
    return [p.strip(" ,.;!") for p in parts if p.strip(" ,.;!")]


def parse(story, kw, companies):
    """Return (shocks {company: severity 0-100}, stops [explanations])."""
    text = story.lower()
    companies_by_phrase = _company_lookup(kw)
    places_by_phrase = _place_lookup(kw)
    sev_words = kw["severity_words"]
    makers = companies[companies["makes_here"] == 1]

    shocks, stops = {}, []
    previous = kw["default_severity"]
    for k, stop in enumerate(split_stops(text, kw)):
        names, rest = _find(stop, companies_by_phrase)
        places, _ = _find(rest, places_by_phrase)
        actions, _ = _find(stop, sev_words)
        targets = set()
        for n in names:
            targets |= companies_by_phrase[n]
        for p in places:
            for country in places_by_phrase[p]:
                targets |= set(makers.index[makers["country"] == country])
        base = max((sev_words[a] for a in actions), default=previous)
        severity = min(100, round(base * (1 + kw["escalation_per_step"] * k)))
        previous = base
        for t in targets:
            shocks[t] = max(shocks.get(t, 0), severity)
        stops.append({"stop": k + 1, "text": stop, "companies": names, "places": places,
                      "action_words": actions, "severity": severity, "targets": sorted(targets)})
    return shocks, stops


STOP_WORDS = {"lands", "land", "landed", "in", "on", "at", "and", "arrives", "appears", "rises",
              "comes", "near", "over", "from", "to", "into", "suddenly", "who", "that", "which"}


def headline(story, ai_hit, kw):
    """A fun one-line headline, e.g. 'Giant monster wipes out 34% of global AI chip supply'."""
    lower = story.lower()
    cut = len(story)
    for w in list(kw["severity_words"]) + kw["path_words"]:
        m = _phrase_regex(w).search(lower)
        if m:
            cut = min(cut, m.start())
    words = []
    for w in story[:cut].strip(" ,.").split():
        if w.lower() in STOP_WORDS:
            break
        words.append(w)
    if words and words[0].lower() in ("a", "an", "the"):
        words = words[1:]
    subject = " ".join(words[:5]) or "This scenario"
    subject = subject[0].upper() + subject[1:]
    plural = subject.lower().endswith("s") and not subject.lower().endswith("ss")
    pct = round(ai_hit * 100)
    if pct < 1:
        return f"{subject} {'barely touch' if plural else 'barely touches'} global AI chip supply"
    if pct >= 50:
        verb = "wipe out" if plural else "wipes out"
    elif pct >= 20:
        verb = "knock out" if plural else "knocks out"
    else:
        verb = "dent" if plural else "dents"
    return f"{subject} {verb} {pct}% of global AI chip supply"
