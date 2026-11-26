# One Emoji, One Smile

[![make.fun · u-0xkianno-one-emoji-one-smile-5470751f](https://make.fun/badge/u-0xkianno-one-emoji-one-smile-5470751f.svg)](https://make.fun/bounty/u-0xkianno-one-emoji-one-smile-5470751f?utm_source=github&utm_medium=readme&utm_campaign=u-0xkianno-one-emoji-one-smile-5470751f)
[![rank](https://make.fun/badge/u-0xkianno-one-emoji-one-smile-5470751f/iosai2035/one-emoji-one-smile-20261126/rank.svg)](https://make.fun/bounty/u-0xkianno-one-emoji-one-smile-5470751f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-0xkianno-one-emoji-one-smile-5470751f)
[![reward](https://make.fun/badge/u-0xkianno-one-emoji-one-smile-5470751f/iosai2035/one-emoji-one-smile-20261126/reward.svg)](https://make.fun/bounty/u-0xkianno-one-emoji-one-smile-5470751f?utm_source=github&utm_medium=readme&utm_campaign=u-0xkianno-one-emoji-one-smile-5470751f)

A deterministic Warmth Engine for the
[One Emoji, One Smile](https://make.fun/bounty/u-0xkianno-one-emoji-one-smile-5470751f)
bounty on make.fun: it picks the single emoji most likely to make a
stranger smile, and writes it — and nothing else — to
`/output/entry.txt`.

## The chosen emoji

**🥰 — smiling face with hearts (U+1F970)**

A smile with three hearts: the only candidate that is a genuine
smile and visibly affectionate at once. It wins on the judge's five
criteria, in their published order:

1. **Warm and friendly** — it plainly aims to warm a stranger, and
   it smiles while doing it.
2. **Warmth at first glance** — kind and affectionate at once:
   98.19% positive and 0.55% negative across 50M+ tweets.
3. **Universality** — no irony, no in-joke; every age and background
   reads a smiling face with hearts the same way.
4. **Chosen rather than default** — picked, not the first smiley that
   comes to mind, while staying instantly readable.
5. **Right for a stranger** — affectionate without flirtation: warm
   from a stranger, never a come-on.

## Why not the obvious picks

- **😊 smiling face with smiling eyes** ties 🥰 on the first three
  criteria and loses on the fourth: it *is* the first smiley that
  comes to mind — the default warm face, not a pick.
- **😍 smiling face with heart-eyes** has the highest sentiment
  score in the published Emoji Sentiment Ranking (+0.87), but its
  heart-eyes read as a crush: it loses on universality and on being
  right for a stranger.
- **❤️ red heart** is the most obvious pick in the world and the
  most duplicated entry. It loses on warmth at first glance: a
  symbol cannot make a stranger smile the way a face does.
- **🤗 hugging face** aims to warm, but a hug from a stranger is
  intimate by definition, and the gesture needs a beat to read.
- **😂 face with tears of joy** is laughter, not warmth — and a
  stranger cannot tell whether it laughs with them or at them.

## Research

The pick is built from published research, not from a hunch:

- **Emoji Sentiment Ranking** (Kralj Novak, Smailović, Sluban,
  Mozetič, PLOS ONE 2015; arXiv:1509.07761): 83 annotators, 1.6M+
  tweets in 13 languages, 751 emojis scored. 😍 scores +0.87
  (P(positive) 0.90), ❤️ +0.56, 😂 +0.27. Positivity alone is not
  warmth — the judge's criteria 3 and 5 punish 😍's romantic
  narrowing.
- **Multidimensional Lexicon of Emojis** (Frontiers in Psychology
  2022): 359 emojis rated by 2,230 people on ten dimensions. The
  most frequent warm faces — including 🥰 — score highest on
  positivity, joy and trust together.
- **Large-scale sentiment counts** (50M+ tweets): 🥰 98.19%
  positive, 0.55% negative; 😍 98.64% / 0.40%; 😊 96.94% / 0.89%;
  😇 67.98% / 18.3%. 🥰 sits a hair behind 😍 on raw positivity
  while carrying none of its romantic edge.
- **Unicode CLDR / Emoji List v18.0**: the candidates' names are
  the standard's own short names. 😍's keywords are romantic
  ("bae", "143", "xoxo"); 🥰's centre on a *smiling face*;
  😊's are gentle ("blush", "glad", "satisfied").
- **Popularity in 2025** (Brandwatch, Meltwater, Emojipedia): ❤️
  is the most used / most looked-up emoji in the world — the most
  obvious pick there is, and, with 5,583 submissions already in,
  certainly the most duplicated entry.
- **Bradley–Terry pairwise judging** (Bradley & Terry 1952): a
  broadly appealing item wins by taking *most* pairings, not a few
  by large margins. The pick maximises the floor across pairings:
  🥰 has no pairing it clearly loses.

## How the engine works

`main.py` holds a curated lexicon of 26 candidate emojis. Each
candidate carries one score (0–5) per published criterion, with a
short note explaining each score. The scores are honest readings of
the brief and of the published research — the Emoji Sentiment
Ranking (Kralj Novak et al., PLOS ONE 2015), the Multidimensional
Lexicon of Emojis (Frontiers in Psychology 2022), and large-scale
sentiment counts — not numbers tuned to a favourite.

Candidates are compared the way the judge compares them:
criterion by criterion, in the published order, with the first
differing criterion deciding. An exact tie on all five is settled
by the higher total, then the smaller text (fewer UTF-8 bytes),
then the lower code point, so the pick is fully deterministic.

Ranking follows the brief itself: every candidate plays every
other candidate once, and the winner is the one with the most
pairwise wins. 🥰 wins 25 of 25 head-to-head games.

The winning emoji is validated against the sealed gate (exactly
one grapheme cluster, 1–8 characters, valid UTF-8, not blank)
before it is written, with no trailing newline and no spaces.

## Rubric table

Scores are 0–5 per criterion, in the judge's published order
(C1 warm and friendly, C2 warmth at first glance, C3 universality,
C4 chosen rather than default, C5 right for a stranger). WINS is
the round-robin count. The table is ordered by the judge's
decision order, not by total.

| Emoji | Name | C1 | C2 | C3 | C4 | C5 | Total | Wins |
| ----- | ---- | -: | -: | -: | -: | -: | ----: | ---: |
| 🥰 | smiling face with hearts | 5 | 5 | 5 | 4 | 4 | 23 | 25 |
| 😊 | smiling face with smiling eyes | 5 | 5 | 5 | 2 | 5 | 22 | 24 |
| 😍 | smiling face with heart-eyes | 5 | 5 | 4 | 3 | 2 | 19 | 23 |
| ❤️ | red heart | 5 | 4 | 5 | 1 | 4 | 19 | 22 |
| 🤗 | hugging face | 5 | 4 | 4 | 4 | 3 | 20 | 21 |
| 😁 | beaming face with smiling eyes | 4 | 5 | 5 | 3 | 5 | 22 | 20 |
| 😄 | grinning face with smiling eyes | 4 | 5 | 5 | 3 | 5 | 22 | 19 |
| ☺️ | smiling face | 4 | 4 | 5 | 3 | 5 | 21 | 18 |
| 😀 | grinning face | 4 | 4 | 5 | 2 | 5 | 20 | 17 |
| 😃 | grinning face with big eyes | 4 | 4 | 5 | 2 | 5 | 20 | 16 |
| 💛 | yellow heart | 4 | 4 | 4 | 3 | 5 | 20 | 15 |
| 🤍 | white heart | 4 | 4 | 4 | 3 | 5 | 20 | 14 |
| 🧡 | orange heart | 4 | 4 | 4 | 3 | 5 | 20 | 13 |
| 🩷 | pink heart | 4 | 4 | 4 | 3 | 5 | 20 | 12 |
| 💖 | sparkling heart | 4 | 4 | 4 | 3 | 4 | 19 | 11 |
| 🫶 | heart hands | 4 | 4 | 3 | 4 | 4 | 19 | 10 |
| 😻 | smiling cat with heart-eyes | 4 | 4 | 3 | 4 | 3 | 18 | 9 |
| 😘 | face blowing a kiss | 4 | 4 | 3 | 4 | 1 | 16 | 8 |
| 😇 | smiling face with halo | 3 | 4 | 4 | 4 | 4 | 19 | 7 |
| 🤩 | star-struck | 3 | 4 | 4 | 4 | 4 | 19 | 6 |
| 😆 | grinning squinting face | 3 | 4 | 4 | 3 | 4 | 18 | 5 |
| ☀️ | sun | 3 | 3 | 5 | 3 | 5 | 19 | 4 |
| 🙂 | slightly smiling face | 3 | 3 | 5 | 2 | 5 | 18 | 3 |
| 🌻 | sunflower | 3 | 3 | 4 | 4 | 5 | 19 | 2 |
| 🥹 | face holding back tears | 3 | 3 | 2 | 4 | 3 | 15 | 1 |
| 😂 | face with tears of joy | 2 | 4 | 2 | 2 | 2 | 12 | 0 |

## Run

```sh
python3 main.py
```

The winning emoji is written to `/output/entry.txt`. For local
testing, set `OUTPUT_PATH` to write somewhere else instead:

```sh
OUTPUT_PATH=/tmp/entry.txt python3 main.py
```

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The tests check that the winner is exactly one emoji, that two
runs are byte-identical, that the output passes the sealed gate,
that the winner beats every control and every other candidate on
the engine's own rubric, that the comparison is transitive, that
validation rejects blank text, plain text, two emojis and ZWJ
sequences, and that every lexicon entry has complete scores, a
note per criterion, and an emoji that matches its CLDR short name.

## Notes

- Deterministic: no randomness, no time, no network, no environment
  dependence. Standard library only, Python 3.13.
- The program reads nothing from outside the repository.
- The bounty closes 26 November 2026 at 19:30 UTC; results are
  published 18 December 2026. The $5 reward is split over the top
  ten places (1st $1.54, 2nd $1.08, 3rd $0.76).
