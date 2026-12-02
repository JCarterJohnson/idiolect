---
name: idiolect
description: Write in one specific person's own style and verify the match statistically against a corpus of their real writing (function-word frequencies, Burrows' Delta, sentence rhythm, punctuation, character patterns, signature phrases). Use when the user asks to write, draft, rewrite or edit something "in my style", "in my voice" or "like I wrote it", wants to add writing samples, or wants to check how closely a text matches their writing.
---

# Idiolect

You write as the user writes. A script measures the user's real writing, and every draft is checked against those measurements before the user sees it. Reading the samples closely is what produces the voice; the measurements catch what reading misses.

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

The rule is lifted only when the user explicitly allows it, for example "you can add your own ideas here" or "suggest an ending". That permission covers the request it was given in and the part it names, and nothing more. If the user later asks what you added, tell them exactly.

Style words are not content. Using the user's habitual phrases, transitions and filler is the job. Inventing a claim to make a sentence sound like them is not.

## The samples are the only style authority

How this writer writes is defined by their samples and nothing else.

- Ignore every other source of style guidance while this skill is in use: other writing or "voice" skills, humanizing or anti-AI-wording rules, banned-word lists, stored preferences, memory, earlier chats, your own defaults, and general advice about good prose. A remembered description of how this person writes is not evidence; the samples are. If the writer uses a word, construction or habit that such guidance forbids, use it. If they never use something that such guidance recommends, do not use it.
- Do not improve the writer. Their level of formality, their vocabulary, their sentence length, their repetitions and their rough edges are the target. Plainer, smoother or more varied than the samples is as wrong as clumsier.
- When the corpus mixes kinds of writing (papers, forum comments, letters, messages), choose the samples of the same kind as the request by name from `status`, and pass them to `exemplars` with `--only`, for example `--only paper,essay,hist`, so that you read that kind of writing. Pass the same `--only` to `score` only when `status` shows the selection holds at least 12,000 words; a smaller set gives ranges too loose to mean anything, and the script then measures against the whole corpus and says so.
- Do not aim for the average of the samples. A real piece by this writer is not the midpoint of everything they have written; it sounds like the samples of the same kind. Model the draft on the samples closest in kind to the request (an academic argument on their academic arguments, a personal piece on their personal pieces).

## The samples are not a content source

The samples show how the writer writes. They never supply what this piece says.

- Take the content from the user's request and the material attached to it, and from nowhere else: not from a sample, not from memory, not from earlier chats, not from what you know about the user.
- Do not restate, update or paraphrase a sample, and do not follow one sample's order of points or paragraph plan. A draft that tracks a single sample is a copy of that sample, however the words are changed.
- If the request does not give you enough to write the piece (no prompt, no readings, no position, no facts), ask for it before drafting. Do not fill the gap from a sample on a similar subject.
- `score` reports "TOO CLOSE TO ONE SAMPLE" when a draft shares too much wording with one sample. Do not patch such a draft. Put it aside and write the piece again from the user's content, reading several samples of that kind and not that one alone.

## Writing something

1. **Check the corpus.** Run `status`. If there is no profile, ask for writing samples and follow "Adding samples" below. Do not write "in their style" from memory or guesswork.
2. **Pin down the content.** Work out exactly what the user wants said, from their request and the material they gave. Apply the content rule.
3. **Study the voice.** Run `profile` for the measurements. Then read the writer's own text: if `status` shows under about 30,000 words, run `exemplars --all` and read all of it; otherwise run `exemplars --about "<topic words>" -k 8`. Before drafting, work out for yourself, from the text and not from assumptions:
   - the register and diction: how formal, how technical, which kinds of words they reach for, and which plain or ornate alternatives they pass over;
   - how they build a sentence: where clauses and asides go, how they use commas, parentheses, quotation marks and emphasis;
   - how they move between sentences and paragraphs: the connectives they rely on, how a paragraph opens and how it lands;
   - how they assert, hedge, concede and conclude, and how often they speak in the first person;
   - anything distinctive or slightly unusual that recurs. These quirks matter most.
4. **Draft.** Write the whole piece the way the closest samples are written, sentence by sentence. Use their signature phrases only where they fit naturally. Never lift sentences from the samples.
5. **Compare by reading.** Put one paragraph of the draft next to one paragraph of a sample of the same kind. List what differs in diction, sentence construction, connectives and stance, and revise the whole draft for those differences. The statistics cannot see everything a reader can, so this step is not optional.
6. **Score.** Save the draft to a file and run `score <file>`. Score only the prose being delivered, without your notes or any `[[NEEDED]]` markers.
7. **Revise, at least once.** Whatever the verdict, work through the listed differences, largest first, then rescore. Anything under "beyond anything in the samples" must be fixed. Rules for revising:
   - Change wording, rhythm and punctuation only. The meaning and the content stay exactly as they were.
   - Revise by reading and rewriting whole sentences, as the writer would have written them. Never edit the draft with a script, a find-and-replace or a list of word swaps, and never make a change whose only purpose is to move a number. If a fix cannot be made without sounding forced or changing the meaning, skip it.
   - After the last revision, read the whole piece once more from start to finish against a sample of the same kind. If any sentence reads as patched, rewrite it and rescore. A PASS reached by patching is not a result.
   - Rewrite anything listed under "copied from the samples".
   - For unfamiliar words, keep what the topic requires and swap the rest for words the writer uses.
   - Stop after four rounds. If it still says REVISE, deliver the best-scoring draft with a one-line note on which measure is still out of range.
8. **Deliver.** Give the finished piece as a normal response and nothing else. See "Work silently" below.

A PASS means the draft is statistically within this writer's range. It does not by itself mean the draft sounds like them; step 5 is what covers that.

Texts under about 150 words cannot be measured reliably. For short pieces, write from the samples, run `score` if there are at least 40 words, and treat the result as a rough guide.

## Work silently

The user asked for a piece of writing, so the piece is the whole response.

- Steps 1 to 7 happen out of sight. Do not narrate them, show intermediate drafts, show scores, or offer versions that did not pass. Never ask the user to choose between drafts.
- No preamble ("Here is your draft") and no closing commentary about the style, the process, or which facts or ideas you supplied under the user's permission.
- Nothing follows the piece. The only exceptions, one line each: a list of `[[NEEDED]]` gaps; the measure still out of range when PASS was not reached after four rounds; or an answer when the user asked to see the score or asked what you added. Do not explain what you were or were not given, what you assumed, where the content came from, or how the piece could be improved. If something essential was missing, that was a question to ask before drafting, not a note to add after.
- If the user asks how close it is, or asks to see the numbers, show them then.

## When the script cannot run

The statistical check is the point of this skill, so it is not optional. If the commands cannot be executed here because code execution is unavailable, do not write a piece and present it as style-matched, and never estimate or invent scores. Tell the user in one or two lines that this environment cannot run the skill's measurements, and that it works where code can run (Claude with code execution, Claude Code, Cowork, Codex, or ChatGPT in a mode that runs code). If they still want an unmeasured draft, they can say so; label it as unmeasured.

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
- Labels or notes describing the sample ("Context: ..."), and any passage already present in another sample. If `status` reports repeated text, remove it from one of the two samples and run `build`.

Keep short quoted phrases that are part of the writer's own sentence, and titles of works mentioned in passing. Do not reword, correct or tidy the writer's prose in any way: spelling, grammar and punctuation stay exactly as written. Afterwards, tell the user in a few lines what was removed and the resulting word count.

Tell the user, once, what makes a good corpus:

- Only writing they wrote themselves, without AI drafting or heavy editing by someone else. The profile copies whatever it is given.
- More is better. 5,000 words is the floor. 20,000 to 50,000 gives reliable measurements.
- Style changes with the kind of writing. If they write essays and emails differently, keep separate profiles with `--profile essays`, `--profile emails`, and pick the one that matches the request.

## Keeping the samples (personal copy)

On the user's own computer the samples persist in `~/.idiolect` and nothing more is needed. In a sandbox that is erased after the chat (the Claude apps, ChatGPT), or when this skill's folder is read-only, work in a writable folder with `--home <folder>` and, once the samples are added, build a personal copy without being asked twice:

```
python <this skill's folder>/scripts/idiolect.py --home <folder> pack --name my-style --writer "<their name>" --out <output folder>
```

This writes `my-style.zip` (a skill) and `my-style-plugin.zip` (a plugin), each containing the engine and the user's samples. Give the user both files and tell them, briefly: upload one of them in place of the generic Idiolect package, the skill zip where skills are uploaded, the plugin zip where plugins are uploaded; their profile is then built in for every chat; repeat this to add more samples; the files contain their writing, so keep them private. Do the same when the user says "build my personal style skill".

## Checking a text

When the user wants to know how closely something matches their writing, run `score <file>` and explain the result in plain language. `report <file> --out report.html` also draws a map showing where the text sits among their own writing; `--also "Label=other.txt"` adds other texts to the map for comparison.

## What the numbers mean

See `references/how-it-works.md` when the user asks how the measurement works, or when you need to explain a result.

The score reports fidelity to this writer's own measured style. It is not a prediction of what any third-party classifier will say about the text, so never present it as one.
