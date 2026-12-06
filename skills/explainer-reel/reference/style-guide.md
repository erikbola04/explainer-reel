# Style guide (measured from the original reel and its slide deck)

## Canvas and bands (1080 x 1920, 30 fps, about 40 s)

| y (px) | band |
|---|---|
| 98 | progress bar, 4 px, orange fill = elapsed/total |
| 134 | eyebrow: project name, DM Sans 700 26 px, tracking .17em, uppercase, orange |
| 188 | sub-label: current scene name, DM Sans 500 28 px, muted `#b0a69a` |
| 250-1290 | **stage**: scene illustrations and big type |
| 1300-1490 | **caption band**: white pop-in caption, 1-2 lines, DM Sans 600 66 px, centred |
| 1500-1690 | **subtitle band**: burned by ffmpeg (Arial 50, white on black 60% box, other language). Keep it empty |
| 1690-1920 | safe margin (platform UI covers it) |

Left margin 81 px for everything left-aligned (eyebrow, titles, end card).

## Palette

| token | hex | use |
|---|---|---|
| bg | `#14110f` | background, with a radial glow `#3a2a17` in the middle |
| text | `#f0eae1` | main text (cream white) |
| cream | `#f4ebdd` | plates, receipt, speech bubble |
| orange | `#f2a33a` | the keyword of each phrase, arrows, key numbers, progress, CTA pill |
| teal | `#5fc2b0` | technical / vector words (TF-IDF, SVD, cosine similarity), chips, success |
| red | `#d9534f` | rejected / wrong only |
| muted | `#b0a69a` | sub-label, secondary text |
| card | `#2a221b` / edge `#3a2e22` | cards and table rows |

Rule: at most one orange and one teal highlight per caption; everything else is cream on dark. No other hues.

## Type

- Display (titles, end card): **Fraunces** 600, optical size 144 (high contrast serif), 96-124 px, line-height 1.0, orange on the key word.
- Text: **DM Sans** 400-700. Lede 38 px / 1.3.
- Numbers, code, formulas, chips: **JetBrains Mono** 500.
- One idea per screen; a title never exceeds 3 lines; no paragraphs on screen.

## Motion (all deterministic, functions of time)

- Entrance of any element: fade in + rise 24 px over .35 s (`data-fx="rise"`); important objects `pop` (scale .55 -> 1.06 -> 1).
- Scenes cross-fade: .2 s in, .15 s out. Scenes last 3-6 s; 4-6 scenes per reel.
- Captions: fade in .11 s, pop .55 -> 1.06 -> 1 in .28 s, fade out .14 s; each caption stays on screen for the whole phrase.
- Continuous motion only where it explains something (a vector sweeping towards another one, rows re-ordering, numbers
  drifting). Ease with `Reel.p(t, a, b, 'inOut')`.
- Stagger the lines of a title by .4 s.

## Figures

Flat shapes, two or three tones per object, no outlines, palette colours only (see `assets/figures/README.md`).
Dishes sit on cream circles (ring in orange when they are "the answer"). Isometric icons on dark plates for abstract
steps. Vectors: sparse grid (a bill as 1,200 mostly empty numbers) -> funnel -> teal bars (64 dense numbers) -> arrows on a plane,
the angle between them is the similarity. Speech bubble: cream, rounded, tail pointing at the speaker.

## Story arc used by the original reel (~40 s)

1. Hook as a question over the lamp-lit title (0-3 s).
2. A concrete scene with a character and an object (table orders beer + bravas, asks the waiter) (3-8 s).
3. The naive approach and why it breaks (fixed rules, a swap makes the rule fail) (8-16 s).
4. The idea (each bill becomes a vector; similar ones end up close) with the figure that shows it (16-23 s).
5. The mechanism (angle = cosine similarity, keep the 60 closest) (23-30 s).
6. The business twist (re-rank by margin x price, waiter gets 3 suggestions) (30-36 s).
7. End card: the question again as an answer, one-line description, three dishes, name + event, CTA (36-41 s).
