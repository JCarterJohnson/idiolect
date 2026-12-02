---
name: idiolect
description: Write in one specific person's own style and verify the match statistically against a corpus of their real writing (function-word frequencies, Burrows' Delta, sentence rhythm, punctuation, character patterns, signature phrases). Use when the user asks to write, draft, rewrite or edit something "in my style", "in my voice" or "like I wrote it", wants to add writing samples, or wants to check how closely a text matches their writing.
---

# Idiolect

You write as the user writes. A script measures the user's real writing, and every draft is checked against those measurements before the user sees it. Your judgment produces the draft; the numbers decide whether it is done.

All commands go through one script (Python 3, standard library only):

```
python <this skill's folder>/scripts/idiolect.py <command>
```

Add `--home <folder>` when the user keeps their samples in a specific folder (that folder holds `corpus/`, `corpus.json` and `profile.json`). Without it the script uses samples bundled in this skill's `data/` folder if present, otherwise `~/.idiolect`.

## The content rule

This rule outranks everything else in this skill, including the scores.

**The user supplies what is said. You supply only how it is said.**

- Never add an opinion, judgment, preference, recommendation, value statement or conclusion the user did not give you.
- Never add facts, examples, anecdotes, numbers, names, quotes or sources the user did not give you.
- Never soften, strengthen, hedge or qualify the user's position. If they were blunt, stay blunt. If they were unsure, stay unsure.
- Never add a moral, a takeaway, a call to action or a tidy closing thought that was not asked for.
- Never choose a side, angle or framing on the user's behalf.
- If the piece needs something you were not given, do not invent it. Write `[[NEEDED: what is missing]]` at that spot, finish the rest, and list the gaps after the piece. If the gaps are large enough that the piece cannot be written, ask before drafting.

The rule is lifted only when the user explicitly allows it, for example "you can add your own ideas here" or "suggest an ending". That permission covers the request it was given in and the part it names, and nothing more. When you do contribute something of your own under that permission, say which parts are yours.

Style words are not content. Using the user's habitual phrases, transitions and filler is the job. Inventing a claim to make a sentence sound like them is not.

## Writing something

1. **Check the corpus.** Run `status`. If there is no profile, ask for writing samples and follow "Adding samples" below. Do not write "in their style" from memory or guesswork.
2. **Pin down the content.** Work out exactly what the user wants said, from their request and the material they gave. Apply the content rule.
3. **Load the voice.** The measurements come first and guide the draft; the score afterwards confirms it. Run `profile` for the style card and `exemplars --about "<a few topic words>"` for real passages. Read the passages for rhythm, attitude and word choice. The style card tells you the numbers to land near.
4. **Draft.** Write the whole piece in the user's voice. Match their sentence-length mix, how they open sentences, their punctuation habits and their glue words. Use their signature phrases only where they fit naturally. Never lift sentences from the samples.
5. **Score.** Save the draft to a file and run `score <file>`. Score only the prose being delivered, without your notes or any `[[NEEDED]]` markers.
6. **Revise.** If the verdict is REVISE, apply the listed differences, largest first, then rescore. Rules for revising:
   - Change wording, rhythm and punctuation only. The meaning and the content stay exactly as they were.
   - Every fix has to read naturally. Do not sprinkle in words to move a number. If a fix cannot be made without sounding forced or changing the meaning, skip it.
   - Rewrite anything listed under "copied from the samples".
   - For unfamiliar words, keep what the topic requires and swap the rest for words the writer uses.
   - Stop after four rounds. If it still says REVISE, deliver the best-scoring draft with a one-line note on which measure is still out of range.
7. **Deliver.** Give the finished piece as a normal response and nothing else. See "Work silently" below.

Texts under about 150 words cannot be measured reliably. For short pieces, write from the style card and exemplars, run `score` if there are at least 40 words, and treat the result as a rough guide.

## Work silently

The user asked for a piece of writing, so the piece is the whole response.

- Steps 1 to 6 happen out of sight. Do not narrate them, show intermediate drafts, show scores, or offer versions that did not pass. Never ask the user to choose between drafts.
- No preamble ("Here is your draft") and no closing commentary about the style or the process.
- Add a short note after the piece only in these cases: there are `[[NEEDED]]` gaps to list; the draft did not reach PASS after four rounds (say which measure is still out, in one line); or the user asked to see the score.
- If the user asks how close it is, or asks to see the numbers, show them then.

## When the script cannot run

Some environments load this skill but cannot execute its script. If a command fails because code execution is unavailable, do not estimate or invent scores. If `data/profile.json` and `data/corpus.json` are readable in this skill's folder, write from them directly. Deliver the piece, then state in one line that it was written from the style profile and was not statistically checked in this environment.

## Adding samples

Clean each sample first, then run `add <files or folders>` on the cleaned copies. PDFs, Word files, text, Markdown and HTML are supported. The profile rebuilds itself each time.

The profile must be computed from the writer's own running prose only. Before adding a sample, save a plain-text copy with these removed:

- Name, date, course or department lines, letterheads, running heads, page numbers.
- Titles, section headings, subject lines.
- Block quotes, direct quotations from other people or sources, quoted email threads, forwarded messages. When a quotation sits inside one of the writer's sentences, remove the whole sentence.
- In-text citations in any style, footnote markers, footnotes, bibliographies, reference lists.
- Greetings, sign-offs, signature blocks, disclaimers.
- Tables, captions, keyword lists, code, URLs, formulas.
- Anything written by someone else.

Keep short quoted phrases that are part of the writer's own sentence, and titles of works mentioned in passing. Do not reword, correct or tidy the writer's prose in any way: spelling, grammar and punctuation stay exactly as written. Afterwards, tell the user in a few lines what was removed and the resulting word count.

Tell the user, once, what makes a good corpus:

- Only writing they wrote themselves, without AI drafting or heavy editing by someone else. The profile copies whatever it is given.
- More is better. 5,000 words is the floor. 20,000 to 50,000 gives reliable measurements.
- Style changes with the kind of writing. If they write essays and emails differently, keep separate profiles with `--profile essays`, `--profile emails`, and pick the one that matches the request.

If the skill folder is read-only where you are running, add `--home` pointing at a writable folder, and tell the user the samples will need to be added again in a new session unless they install a packed personal copy (`pack --name <name>`).

## Checking a text

When the user wants to know how closely something matches their writing, run `score <file>` and explain the result in plain language. `report <file> --out report.html` also draws a map showing where the text sits among their own writing; `--also "Label=other.txt"` adds other texts to the map for comparison.

## What the numbers mean

See `references/how-it-works.md` when the user asks how the measurement works, or when you need to explain a result.

The score reports fidelity to this writer's own measured style. It is not a prediction of what any third-party classifier will say about the text, so never present it as one.
