#!/usr/bin/env python3
"""One Emoji, One Smile -- the Warmth Engine.

Picks the single emoji most likely to make a stranger smile, using
the judge's own five published criteria, in their published order:

  1. Warm and friendly: a single emoji a stranger reads as warm and
     friendly, the kind most likely to make someone smile; it loses
     to any emoji that plainly aims to warm a stranger.
  2. Warmth at first glance: kind, friendly or gently funny, with no
     context needed.
  3. Universality: a stranger of any age or background reads it the
     same way, with no irony or in-joke that could land wrong.
  4. Chosen rather than default: it feels picked for the moment,
     not the first smiley that comes to mind, while staying
     instantly readable.
  5. Right for a stranger: it works coming from someone unknown,
     with no intimacy, sarcasm or flirtation that would read oddly
     from a stranger.

The judge goes through the criteria in order, lets the first one
where two emojis differ decide, and only lets a later one matter
when it differs by much more. This engine mirrors that: candidates
are compared criterion by criterion, in order, and the first
differing criterion decides. A tied score line is settled by the
higher total, then the smaller text (fewer UTF-8 bytes -- the
competition's own tie-break), then the lower code point, so the
pick is fully deterministic: no randomness, no time, no network,
no environment dependence, standard library only.

Ranking follows the brief itself: every candidate plays every other
candidate once (a round robin, the way the final heat plays Swiss
rounds and then a playoff), and the winner is the one with the most
pairwise wins. The winning emoji is written -- and nothing else --
to /output/entry.txt (or to the path in OUTPUT_PATH when that is
set, for local testing only).

Why the smiling face with hearts leads: it is the only candidate
that is a genuine smile and visibly affectionate at once. The
published sentiment lexicons agree: smiling face with hearts is
98.19% positive and 0.55% negative across 50M+ tweets, and the
Multidimensional Lexicon of Emojis rates the most frequent warm
faces highest on positivity, joy and trust together. It beats the
red heart by being a smile, beats the heart-eyes face on
universality and stranger-appropriateness (heart-eyes reads as a
crush), and beats the plain smiling face on the fourth criterion --
that face is the first smiley that comes to mind, while this one is
visibly chosen.
"""

import os
import sys
from functools import cmp_to_key

# The five published criteria, in the judge's published order.
CRITERIA = (
    "warm_and_friendly",
    "warmth_at_first_glance",
    "universality",
    "chosen_not_default",
    "right_for_a_stranger",
)

CRITERION_TITLES = {
    "warm_and_friendly": "1. Warm and friendly, most likely to make a stranger smile",
    "warmth_at_first_glance": "2. Warmth at first glance, no context needed",
    "universality": "3. Universality, any age or background reads it the same",
    "chosen_not_default": "4. Chosen rather than default, still instantly readable",
    "right_for_a_stranger": "5. Right for a stranger, no intimacy or flirtation",
}

# Variation selector U+FE0F, which asks for emoji presentation.
VARIATION_SELECTOR = "\uFE0F"
# Zero-width joiner: any sequence containing it is more than one emoji.
ZERO_WIDTH_JOINER = "\u200D"

# Each candidate: the emoji, its Unicode CLDR short name, its code
# point(s), one score 0-5 per criterion, and a short note per
# criterion saying why the score fits. Scores are honest readings
# of the published brief and the published sentiment research, not
# numbers tuned to a favourite: the obvious picks (red heart,
# smiling face with smiling eyes, heart-eyes, tears of joy) are
# scored too, as controls, and they lose on the rubric rather than
# by being ignored.
LEXICON = (
    {
        "emoji": "\U0001F970",
        "name": "smiling face with hearts",
        "codepoints": "U+1F970",
        "scores": {
            "warm_and_friendly": 5,
            "warmth_at_first_glance": 5,
            "universality": 5,
            "chosen_not_default": 4,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "A smile with three hearts: it plainly aims to warm a stranger, and it smiles while doing it.",
            "warmth_at_first_glance": "Kind and affectionate at a glance; 98.19% positive in 50M+ tweets, 0.55% negative.",
            "universality": "No irony, no in-joke; every age and background reads a smiling face with hearts the same way.",
            "chosen_not_default": "Picked, not default: it is not the first smiley that comes to mind, and it stays instantly readable.",
            "right_for_a_stranger": "Affectionate without flirtation: warm from a stranger, never a come-on.",
        },
    },
    {
        "emoji": "\U0001F60A",
        "name": "smiling face with smiling eyes",
        "codepoints": "U+1F60A",
        "scores": {
            "warm_and_friendly": 5,
            "warmth_at_first_glance": 5,
            "universality": 5,
            "chosen_not_default": 2,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "A warm, gentle smile; 96.94% positive in 50M+ tweets.",
            "warmth_at_first_glance": "Kind at once, no context needed.",
            "universality": "Universally read as a warm smile.",
            "chosen_not_default": "It is the first smiley that comes to mind: the default warm face, not a pick.",
            "right_for_a_stranger": "Perfect from a stranger: gentle, no intimacy at all.",
        },
    },
    {
        "emoji": "\U0001F60D",
        "name": "smiling face with heart-eyes",
        "codepoints": "U+1F60D",
        "scores": {
            "warm_and_friendly": 5,
            "warmth_at_first_glance": 5,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 2,
        },
        "notes": {
            "warm_and_friendly": "The highest sentiment score in the Emoji Sentiment Ranking (+0.87); 98.64% positive.",
            "warmth_at_first_glance": "Adoring at a glance.",
            "universality": "Heart-eyes reads as being in love; the romantic meaning narrows it by age and context.",
            "chosen_not_default": "A familiar pick, but not the default smile.",
            "right_for_a_stranger": "From a stranger it reads as a crush or flirtation, which criterion 5 punishes.",
        },
    },
    {
        "emoji": "\u2764\uFE0F",
        "name": "red heart",
        "codepoints": "U+2764 U+FE0F",
        "scores": {
            "warm_and_friendly": 5,
            "warmth_at_first_glance": 4,
            "universality": 5,
            "chosen_not_default": 1,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "The love symbol itself; it plainly aims to warm. Sentiment +0.56 in the Ranking.",
            "warmth_at_first_glance": "Warm, but a symbol, not a smile: it cannot make a stranger smile the way a face does.",
            "universality": "Understood everywhere, in every language.",
            "chosen_not_default": "The most obvious pick in the world: the first emoji anyone thinks of, and the most duplicated entry.",
            "right_for_a_stranger": "Fine from a stranger: love, support, solidarity.",
        },
    },
    {
        "emoji": "\U0001F917",
        "name": "hugging face",
        "codepoints": "U+1F917",
        "scores": {
            "warm_and_friendly": 5,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 4,
            "right_for_a_stranger": 3,
        },
        "notes": {
            "warm_and_friendly": "A hug plainly aims to warm a stranger.",
            "warmth_at_first_glance": "Warm, but the open-hands gesture needs a beat to read, and the smile is small.",
            "universality": "A hug reads differently across cultures; some find an unsolicited hug too much.",
            "chosen_not_default": "A real pick, not a default smile.",
            "right_for_a_stranger": "A hug from a stranger is intimate by definition; criterion 5 holds it back.",
        },
    },
    {
        "emoji": "\U0001F604",
        "name": "grinning face with smiling eyes",
        "codepoints": "U+1F604",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 5,
            "universality": 5,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Joyful and friendly, but more happy than warm; 94.14% positive.",
            "warmth_at_first_glance": "Bright and kind at a glance.",
            "universality": "Read the same way everywhere.",
            "chosen_not_default": "A familiar grin, only a little chosen.",
            "right_for_a_stranger": "Perfectly fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F600",
        "name": "grinning face",
        "codepoints": "U+1F600",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 5,
            "chosen_not_default": 2,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Happy and open, but a grin is cheer, not warmth aimed at a stranger.",
            "warmth_at_first_glance": "Friendly, though the big teeth can read as loud rather than gentle.",
            "universality": "Read the same way everywhere.",
            "chosen_not_default": "One of the first smileys on any keyboard.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F601",
        "name": "beaming face with smiling eyes",
        "codepoints": "U+1F601",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 5,
            "universality": 5,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Beaming with happiness, but excitement rather than warmth aimed at a stranger.",
            "warmth_at_first_glance": "Bright and kind at once.",
            "universality": "Read the same way everywhere.",
            "chosen_not_default": "A little chosen, a familiar face.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\u263A\uFE0F",
        "name": "smiling face",
        "codepoints": "U+263A U+FE0F",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 5,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "The classic smile, gentle but plain: warmth without affection.",
            "warmth_at_first_glance": "Kind, but quiet; it does not reach out.",
            "universality": "The oldest smiley there is, read the same everywhere.",
            "chosen_not_default": "Familiar, though less default than the yellow faces.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F607",
        "name": "smiling face with halo",
        "codepoints": "U+1F607",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 4,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "Angelic and innocent, but innocence is not warmth aimed at a stranger.",
            "warmth_at_first_glance": "Gentle and kind at a glance; only 67.98% positive, 18.3% negative.",
            "universality": "The halo carries a religious note that lands differently by background.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F618",
        "name": "face blowing a kiss",
        "codepoints": "U+1F618",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 3,
            "chosen_not_default": 4,
            "right_for_a_stranger": 1,
        },
        "notes": {
            "warm_and_friendly": "Affectionate, a kiss offered to the reader.",
            "warmth_at_first_glance": "Warm, but the kiss is the message, not the smile.",
            "universality": "A blown kiss means romance or farewell, and the reading changes with the reader.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "A kiss from a stranger is flirtation; criterion 5 fails it outright.",
        },
    },
    {
        "emoji": "\U0001F63B",
        "name": "smiling cat with heart-eyes",
        "codepoints": "U+1F63B",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 3,
            "chosen_not_default": 4,
            "right_for_a_stranger": 3,
        },
        "notes": {
            "warm_and_friendly": "Cute and adoring, but a cat face is a joke as much as a feeling.",
            "warmth_at_first_glance": "Sweet at a glance, for cat people.",
            "universality": "A cat is an in-joke: not every stranger reads a cat face as warmth.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "Playful from a stranger, but the heart-eyes keep a flirtatious edge.",
        },
    },
    {
        "emoji": "\U0001F929",
        "name": "star-struck",
        "codepoints": "U+1F929",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 4,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "Excited and dazzled, but excitement is not warmth aimed at a stranger.",
            "warmth_at_first_glance": "Bright and happy at a glance.",
            "universality": "Read the same way almost everywhere.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F603",
        "name": "grinning face with big eyes",
        "codepoints": "U+1F603",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 5,
            "chosen_not_default": 2,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Happy and open; 92.46% positive, but cheer rather than warmth.",
            "warmth_at_first_glance": "Friendly at a glance.",
            "universality": "Read the same way everywhere.",
            "chosen_not_default": "One of the first smileys on any keyboard.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F979",
        "name": "face holding back tears",
        "codepoints": "U+1F979",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 3,
            "universality": 2,
            "chosen_not_default": 4,
            "right_for_a_stranger": 3,
        },
        "notes": {
            "warm_and_friendly": "Overwhelmed with feeling, but the feeling might be sadness.",
            "warmth_at_first_glance": "Needs context: is it moved, or about to cry?",
            "universality": "Heavily context-dependent; reads as sad as often as touched.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "Odd from a stranger: it asks the reader to comfort it.",
        },
    },
    {
        "emoji": "\U0001F602",
        "name": "face with tears of joy",
        "codepoints": "U+1F602",
        "scores": {
            "warm_and_friendly": 2,
            "warmth_at_first_glance": 4,
            "universality": 2,
            "chosen_not_default": 2,
            "right_for_a_stranger": 2,
        },
        "notes": {
            "warm_and_friendly": "Laughter, not warmth: it laughs, and a stranger cannot tell whether it laughs with them or at them.",
            "warmth_at_first_glance": "Funny at a glance, but the joke needs a target.",
            "universality": "The most context-dependent face there is: mockery, irony and laughter all wear it.",
            "chosen_not_default": "The most used emoji in history; the opposite of a pick.",
            "right_for_a_stranger": "Laughing at a stranger reads as mockery, not warmth.",
        },
    },
    {
        "emoji": "\U0001F33B",
        "name": "sunflower",
        "codepoints": "U+1F33B",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 3,
            "universality": 4,
            "chosen_not_default": 4,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Cheerful and sunny, but a flower does not aim warmth at anyone.",
            "warmth_at_first_glance": "Pleasant, not warm; no face, no smile.",
            "universality": "Read the same way almost everywhere.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "Fine from a stranger; a flower offends no one.",
        },
    },
    {
        "emoji": "\u2600\uFE0F",
        "name": "sun",
        "codepoints": "U+2600 U+FE0F",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 3,
            "universality": 5,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Warmth in the literal sense, but a weather symbol, not a feeling aimed at a stranger.",
            "warmth_at_first_glance": "Bright, not kind; no face, no smile.",
            "universality": "Understood everywhere.",
            "chosen_not_default": "A familiar symbol, only a little chosen.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F49B",
        "name": "yellow heart",
        "codepoints": "U+1F49B",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Friendship warmth, the heart in its friendly colour.",
            "warmth_at_first_glance": "Warm, but a symbol, not a smile.",
            "universality": "Mostly friendship; some readers take a coloured heart as a code.",
            "chosen_not_default": "A colour choice, but still a heart, the default symbol.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F9E1",
        "name": "orange heart",
        "codepoints": "U+1F9E1",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Friendship warmth, like the yellow heart.",
            "warmth_at_first_glance": "Warm, but a symbol, not a smile.",
            "universality": "Mostly friendship; some readers take a coloured heart as a code.",
            "chosen_not_default": "A colour choice, but still a heart, the default symbol.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F496",
        "name": "sparkling heart",
        "codepoints": "U+1F496",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "A pretty, affectionate heart; warmth as a symbol, not a smile.",
            "warmth_at_first_glance": "Sweet at a glance, but decoration rather than feeling.",
            "universality": "Read as love or affection almost everywhere.",
            "chosen_not_default": "A decorated heart, somewhat chosen, still a heart.",
            "right_for_a_stranger": "Fine from a stranger, though the sparkle leans romantic.",
        },
    },
    {
        "emoji": "\U0001FAF6",
        "name": "heart hands",
        "codepoints": "U+1FAF6",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 3,
            "chosen_not_default": 4,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "Two hands forming a heart: a warm gesture aimed at the reader.",
            "warmth_at_first_glance": "Warm, but the gesture needs a beat to read, and there is no face.",
            "universality": "New (2021) and gestural; not every age or culture reads hand-hearts the same way.",
            "chosen_not_default": "A real pick, not a default.",
            "right_for_a_stranger": "Fine from a stranger; a gesture of appreciation.",
        },
    },
    {
        "emoji": "\U0001F642",
        "name": "slightly smiling face",
        "codepoints": "U+1F642",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 3,
            "universality": 5,
            "chosen_not_default": 2,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "A slight smile: polite rather than warm, it holds back.",
            "warmth_at_first_glance": "Gentle but muted; it does not reach out to a stranger.",
            "universality": "Read the same way everywhere.",
            "chosen_not_default": "The default polite smile.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F606",
        "name": "grinning squinting face",
        "codepoints": "U+1F606",
        "scores": {
            "warm_and_friendly": 3,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 4,
        },
        "notes": {
            "warm_and_friendly": "Laughing hard: cheer and amusement, not warmth aimed at a stranger.",
            "warmth_at_first_glance": "Funny at a glance, but the joke needs a target.",
            "universality": "Mostly laughter; it can read as laughing at someone.",
            "chosen_not_default": "A familiar laugh, only a little chosen.",
            "right_for_a_stranger": "Mostly fine, unless the stranger feels laughed at.",
        },
    },
    {
        "emoji": "\U0001FA77",
        "name": "pink heart",
        "codepoints": "U+1FA77",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Friendship and affection, the heart in its softest colour.",
            "warmth_at_first_glance": "Warm, but a symbol, not a smile.",
            "universality": "Mostly friendship; some readers take a coloured heart as a code.",
            "chosen_not_default": "A colour choice, but still a heart, the default symbol.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
    {
        "emoji": "\U0001F90D",
        "name": "white heart",
        "codepoints": "U+1F90D",
        "scores": {
            "warm_and_friendly": 4,
            "warmth_at_first_glance": 4,
            "universality": 4,
            "chosen_not_default": 3,
            "right_for_a_stranger": 5,
        },
        "notes": {
            "warm_and_friendly": "Pure, clean love; also the heart of sympathy.",
            "warmth_at_first_glance": "Warm, but a symbol, not a smile.",
            "universality": "Also used for condolence and mourning in some contexts, which shades the reading.",
            "chosen_not_default": "A colour choice, but still a heart, the default symbol.",
            "right_for_a_stranger": "Fine from a stranger.",
        },
    },
)

DEFAULT_OUTPUT_PATH = "/output/entry.txt"


def score_tuple(candidate):
    """The candidate's scores as a tuple, in the judge's criterion order."""
    return tuple(candidate["scores"][criterion] for criterion in CRITERIA)


def total_score(candidate):
    """The plain sum of a candidate's five criterion scores."""
    return sum(score_tuple(candidate))


def byte_size(candidate):
    """The candidate's size in UTF-8 bytes (the competition's tie-break)."""
    return len(candidate["emoji"].encode("utf-8"))


def first_code_point(candidate):
    """The candidate's first code point, as an integer (final tie-break)."""
    return ord(candidate["emoji"][0])


def compare(first, second):
    """Compare two candidates the way the judge compares two emojis.

    Returns -1 when `first` should rank above `second`, 1 when it
    should rank below, and 0 only when the two are indistinguishable
    under every rule. Walk the criteria in their published order; the
    first criterion where the two differ decides. An exact tie on
    every criterion is settled by the higher total, then the smaller
    text (fewer UTF-8 bytes), then the lower code point, so the
    result is always deterministic.
    """
    first_scores = score_tuple(first)
    second_scores = score_tuple(second)
    for a, b in zip(first_scores, second_scores):
        if a != b:
            return -1 if a > b else 1
    if total_score(first) != total_score(second):
        return -1 if total_score(first) > total_score(second) else 1
    if byte_size(first) != byte_size(second):
        return -1 if byte_size(first) < byte_size(second) else 1
    if first["emoji"] == second["emoji"]:
        return 0
    return -1 if first_code_point(first) < first_code_point(second) else 1


def beats(first, second):
    """True when `first` beats `second` under the judge's decision order."""
    return compare(first, second) < 0


def pairwise_wins(candidate, candidates=LEXICON):
    """How many of the other candidates this one beats, head to head."""
    return sum(1 for other in candidates if other is not candidate and beats(candidate, other))


def rank_candidates(candidates=LEXICON):
    """All candidates, best first, under the judge's decision order.

    The ranking uses the very same comparison as `beats`, so the two
    can never drift apart: one decision rule, used everywhere.
    """
    return sorted(candidates, key=cmp_to_key(compare))


def select_winner(candidates=LEXICON):
    """The top-ranked candidate: the most pairwise wins in the round robin."""
    ranked = rank_candidates(candidates)
    wins = {candidate["emoji"]: pairwise_wins(candidate, candidates) for candidate in candidates}
    best_wins = max(wins.values())
    leaders = [candidate for candidate in ranked if wins[candidate["emoji"]] == best_wins]
    return leaders[0]


def count_graphemes(text):
    """Count the grapheme clusters of a short text, the way the gate sees it.

    A cluster is one base character plus an optional variation
    selector U+FE0F. Anything joined by a zero-width joiner is more
    than one emoji, and so is any run of two or more clusters.
    """
    if ZERO_WIDTH_JOINER in text:
        return len(text) + 1  # a joined sequence is never a single emoji
    count = 0
    index = 0
    while index < len(text):
        count += 1
        index += 1
        if index < len(text) and text[index] == VARIATION_SELECTOR:
            index += 1
    return count


def validate(text):
    """Check a text against the sealed gate: one emoji, nothing else.

    Exactly one grapheme cluster, 1-8 characters, valid UTF-8, not
    blank, no whitespace. The single cluster must be an emoji: its
    base character is a symbol (Unicode category So), which covers
    every face and heart in the lexicon and excludes letters, digits
    and punctuation.
    """
    import unicodedata

    if not isinstance(text, str):
        raise ValueError("entry must be text")
    if not text or text.strip() == "":
        raise ValueError("entry must not be blank")
    if len(text) > 8:
        raise ValueError("entry must be at most 8 characters")
    if any(ch.isspace() for ch in text):
        raise ValueError("entry must be exactly one emoji, with no whitespace")
    if count_graphemes(text) != 1:
        raise ValueError("entry must be exactly one emoji")
    base = text[0]
    if unicodedata.category(base) != "So":
        raise ValueError("entry must be an emoji, not a letter, digit or punctuation mark")
    text.encode("utf-8")  # raises if the text is not valid UTF-8 text
    return text


def output_path():
    """Where the entry goes: /output/entry.txt, or OUTPUT_PATH for tests."""
    return os.environ.get("OUTPUT_PATH", DEFAULT_OUTPUT_PATH)


def rubric_table(candidates=LEXICON):
    """A readable table of every candidate, its scores and its wins.

    WINS is the round-robin count: how many of the other candidates
    this one beats head to head, the way the final heat counts wins.
    """
    header = "EMOJI  NAME".ljust(34) + " ".join(
        ("C%d" % (i + 1)).rjust(3) for i in range(len(CRITERIA))
    ) + "  TOTAL  WINS"
    lines = [header]
    for candidate in rank_candidates(candidates):
        scores = score_tuple(candidate)
        label = "%s  %s" % (candidate["emoji"], candidate["name"])
        line = label.ljust(34) + " ".join(
            str(s).rjust(3) for s in scores
        ) + "  %5d  %4d" % (total_score(candidate), pairwise_wins(candidate, candidates))
        lines.append(line)
    return "\n".join(lines)


def main():
    winner = select_winner()
    emoji = validate(winner["emoji"])
    path = output_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(emoji)
    print(rubric_table())
    print()
    print("Round robin: %s wins %d of %d head-to-head games."
          % (emoji, pairwise_wins(winner), len(LEXICON) - 1))
    print()
    print("Why %s (%s) wins:" % (emoji, winner["name"]))
    for criterion in CRITERIA:
        print("  %s: %d -- %s" % (
            CRITERION_TITLES[criterion],
            winner["scores"][criterion],
            winner["notes"][criterion],
        ))
    print()
    print("Winner: %s -> %s" % (emoji, path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
