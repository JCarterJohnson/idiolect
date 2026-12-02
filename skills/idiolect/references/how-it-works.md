# How Idiolect measures style

Stylometry is the statistical study of writing style. Its central finding is that the habits a writer does not think about identify them better than the things they choose on purpose. Topic and vocabulary change from piece to piece. How often someone reaches for "but", "just" or a semicolon barely changes at all.

## The fingerprint

There is no single style number. The profile is roughly 285 measurements, each stored with the writer's typical value and normal range.

| Group | What is measured | Why it matters |
|---|---|---|
| Function words | Uses per 1,000 words of about 250 glue words and contractions ("the", "of", "though", "don't") | Unconscious, frequent and independent of topic. The strongest classical signal of authorship. |
| Sentence structure | Average sentence length, how much it varies, share of short (8 words or fewer) and long (25 or more) sentences, share opening with And, But, So | Captures pacing. Even, mid-length sentences are a common sign that text is not this writer's. |
| Punctuation | Commas, semicolons, colons, dashes, parentheses, question and exclamation marks, quotes, ellipses, contractions | Punctuation habits are stable and personal. |
| Vocabulary | Type-token ratio, root TTR (Guiraud), hapax legomena ratio, Yule's K, moving-window variety, word length, share of long words | How varied and how repetitive the word choice is, and how plain or ornate. |
| Readability | Syllables per word, Flesch-Kincaid grade, Gunning Fog index | How dense the prose is. |
| Character patterns | Counts of every three-character sequence | Picks up word endings, spelling, spacing and phrasing habits that word counts miss. |
| Phrases and words | Recurring two to five word phrases, and the writer's common vocabulary | Used for drafting, and to flag words the writer has never used. |

## The four measures

Each draft gets four measures of distance from the writer. Lower is closer.

1. **Function words (Burrows' Delta).** For each glue word, take how far the draft's rate is from the writer's average rate, measured in units of the writer's own normal variation (a z-score). Delta is the average size of those gaps. This is the standard authorship measure introduced by John Burrows in 2002.
2. **Structure, vocabulary, punctuation, readability.** The same calculation over all the other measurements. The score also shows this distance broken out by category so you can see where a draft is off.
3. **Character patterns.** Cosine distance between the draft's three-character profile and the writer's.
4. **Habits outside the usual range.** A weighted count of individual measurements that fall outside the band where the middle 80% of the writer's pieces sit. Averages can hide one habit that is far off; this does not.

## Calibration: what counts as a match

A distance means nothing by itself, because every writer is inconsistent to a different degree. So Idiolect asks the writer's own text how consistent they are:

1. Cut the corpus into pieces the same length as the draft.
2. For each piece, measure its distance from all the *other* pieces (leave-one-out).
3. The spread of those distances is the writer's natural range at that length.

A draft is "in range" on a measure when it is closer to the writer's average than the limit, which by default is the point 75% of the writer's own pieces fall under. The verdict is PASS when all four measures are in range, each category of the second measure is in range, nothing was copied, and no frequently used feature goes beyond the most extreme value in any of the writer's pieces. The bar is set tighter than the writer's own spread on purpose: it is a target for a generated draft, not a test of who wrote something.

This is why more samples help. More text means more pieces, a tighter estimate of the range, and comparison pieces that can be as long as the draft.

Two more figures are reported for guidance: **phrase overlap** (how many of the draft's word pairs are ones the writer uses repeatedly, the n-gram overlap of classic reports) and **unfamiliar words** (content words the writer has never used).

Several vocabulary figures (type-token ratio, Guiraud, hapax ratio, Yule's K) change with text length, which makes them misleading when two texts of different sizes are compared directly. Idiolect avoids that by always comparing the draft with pieces of the writer's work cut to the draft's length.

## Corrections

When a draft is out of range, the score lists the individual measurements furthest from the writer's habits, each with the draft's value, the writer's average and the writer's usual range. Those are the instructions for the next revision.

## Guard against self-plagiarism

Reusing a favorite phrase is style. Reusing a sentence is copying. Any run of six or more consecutive words that appears verbatim in one sample is reported (a run the writer repeats across samples is a habit and is allowed), and the draft cannot pass until it is rewritten. Change the length with `--max-copy`.

A draft can also avoid long copied runs and still be a reworded version of one sample. So the score counts how many of the draft's three-word sequences occur in each single sample, and compares the highest share with what the writer's own pieces share with samples other than the one they came from. A draft well above that is reported as too close to one sample and cannot pass. Both checks use the whole corpus, even when `--only` narrows the comparison set.

## The map (principal component analysis)

`report` draws every piece of the writer's corpus as a dot on a two-dimensional map, plus the draft. PCA finds the two directions along which the writer's pieces differ most and plots along those. Texts written alike land near each other, so a draft inside the cloud of dots is at home in the writer's work, and one off to the side is not. The map is for looking; the verdict comes from the four measures.

## Limits

- **Statistics are a floor, not the whole of style.** A draft can sit inside the writer's range on every measure and still not read like them; in testing, drafts the writer rejected passed. For that reason `score` will not run on a draft until at least 4,000 words of the samples have been read with `read`, and `compare` sets each paragraph of a draft beside real passages built like it. Register, word choice at the level of meaning, and habits of argument are not counted here. The skill covers them by having the model read the samples and compare the draft against them directly.

- **Short texts are noisy.** Under 150 words there is too little to count. Results are most trustworthy from about 500 words up.
- **Small corpora are loose.** Under 20,000 words the natural range is wide, so more text passes.
- **Genre matters.** A writer's emails and essays differ. Name samples by kind and use `--only`, or keep separate profiles. A comparison set under 12,000 words is not used; the whole corpus is measured against.
- **The profile copies its input.** Samples that were drafted or polished by AI or by an editor teach the profile that style.
- **It measures similarity to one writer.** It is not an AI-text detector and does not predict what any detector will report.
