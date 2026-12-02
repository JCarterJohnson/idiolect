# Idiolect

Idiolect is a skill, packaged as a plugin for Claude and for ChatGPT and Codex, that writes text in a specific person's style and checks each draft statistically against a corpus of that person's writing.

The name is the linguistics term for an individual's distinct way of using language.

## How it works

1. You supply samples of your own writing (PDF, Word, text, Markdown or HTML).
2. A script computes a style profile from the samples: about 285 measurements, each with a typical value and a normal range.
3. When asked to write, the model reads the writer's own text page by page (`read`), choosing the samples closest in kind to the request. The script will not score a draft until at least 4,000 words of the samples have been read in the session.
4. The model drafts one paragraph at a time, modelling each sentence on sentences in the samples.
5. The script sets each paragraph of the draft beside real passages by the writer that are built most like it (`compare`), and the model rewrites the sentences that have no counterpart.
6. The script scores the draft against the corpus and lists the measurements that deviate most.
7. The model revises and rescores, up to four rounds. Only the final text is shown.

Steps 3 to 5 produce the voice. The score in step 6 is a check on counts, and it does not certify that a text sounds like the writer (see [Limitations](#limitations)).

The skill can also start from a draft or rough notes of your own ("put this in my style: ..."). It then keeps your points and your sentences where they already match the samples and rewrites only the rest. This is the most reliable way to use it, because the content and part of the voice are already yours.

The samples are the only style authority. The skill instructs the model to disregard other style guidance, including its own defaults, while it is in use.

The samples supply style, not content. The skill instructs the model not to restate or paraphrase a sample, to ask when the request lacks content, and to revise by rewriting sentences, not by scripted substitutions.

The model controls wording only. The skill instructs it not to add opinions, facts, examples or conclusions that the user did not supply, and to mark missing content as `[[NEEDED: ...]]` instead of inventing it.

## Install

Idiolect needs an environment that can run code, because the measurements are computed by a script. It does not work in a plain chat without code execution.

Use the most capable model available, at a high reasoning or effort setting. The procedure depends on the model reading several thousand words of the samples and rewriting against them, and smaller or faster settings tend to cut that short.

There are two ready-made packages in [`dist/`](dist):

- [`idiolect-skill.zip`](https://github.com/JCarterJohnson/idiolect/raw/main/dist/idiolect-skill.zip): the skill alone.
- [`idiolect-plugin.zip`](https://github.com/JCarterJohnson/idiolect/raw/main/dist/idiolect-plugin.zip): the same skill wrapped as a plugin.

| Where you use it | How to install |
|---|---|
| Claude Code, Cowork | Run `/plugin marketplace add JCarterJohnson/idiolect`, then `/plugin install idiolect@idiolect`. |
| Claude apps (web, desktop) | Download `idiolect-skill.zip`. In Claude, open Settings, then Capabilities, then Skills, and upload it. Code execution must be enabled. |
| Codex | Run `codex plugin marketplace add JCarterJohnson/idiolect`, then install Idiolect from the plugin list. |
| ChatGPT | Download `idiolect-skill.zip`. Open Plugins in the sidebar, choose the Skills tab, select Add, then "Upload from your computer". Use it in a mode that runs code; standard chat does not run plugin scripts. |
| ChatGPT workspace (admins) | Download `idiolect-plugin.zip`. In the admin console open Plugins, select Add, then "Upload plugin". Or import this repository as a marketplace from GitHub. |

The OpenAI steps follow OpenAI's published documentation and have not been tested end to end. Custom GPTs are not supported; OpenAI retires them on December 11, 2026.

## First use

1. Attach or point to things you have written and say "Add these to my writing samples." The skill cleans them (see [Preparing samples](#preparing-samples)) and builds your profile.
2. Say "Write this in my style: ..." and give it the content.

**Where your samples are kept**

- Claude Code, Cowork and Codex run on your computer. Samples are stored in `~/.idiolect` and are read automatically every time.
- The Claude apps and ChatGPT run skills in a temporary sandbox that is erased after each chat. To keep your samples there, say "Build my personal style skill" after adding them. The skill packs itself together with your samples into two files, `my-style.zip` (skill) and `my-style-plugin.zip` (plugin), and gives them to you. Upload one of them the same way as above, in place of the generic package. From then on your profile is built in. To add samples later, repeat this and replace the upload. These files contain your writing, so keep them private.

## What is measured

| Category | Measurements |
|---|---|
| Function words | Rate per 1,000 words of about 250 function words and contractions, combined into Burrows' Delta |
| Vocabulary | Type-token ratio, root TTR (Guiraud), hapax legomena ratio, Yule's K, moving-average TTR, mean word length, share of long (8+ letters) and very long (10+) words, rate of -ly adverbs, share of content words repeated from the two preceding sentences |
| Sentence structure | Mean sentence length, standard deviation, share of sentences of 8 words or fewer, 12 or fewer, and 25 or more, share opening with a conjunction, share opening with a word or short phrase set off by a comma |
| Punctuation | Rates of commas, semicolons, colons, dashes, parentheses, question marks, exclamation marks, quotation marks, ellipses, contractions |
| Readability | Syllables per word, Flesch-Kincaid grade, Gunning Fog index |
| Character patterns | Character trigram frequency profile, compared by cosine distance |
| Phrases | Recurring two to five word sequences, word-pair overlap with the corpus, content words absent from the corpus |

## Scoring

A draft receives four measures of distance from the writer: Burrows' Delta over function words, the mean absolute z-score over the other scalar measurements, the cosine distance of character trigram profiles, and a weighted count of measurements that fall outside the writer's usual (10th to 90th percentile) range.

Thresholds are derived from the corpus, not fixed. The corpus is cut into pieces the same length as the draft, and each piece is measured against the remaining pieces (leave-one-out). This gives the distribution of distances that the writer's own text produces at that length. A draft is in range on a measure when its distance is at or below the 75th percentile of that distribution. The verdict is PASS when all four measures are in range, each category of the second measure (vocabulary, sentence structure, punctuation, readability) is in range, no frequently used feature lies beyond the most extreme value found in any piece of the corpus, the draft contains no run of six or more consecutive words copied from a single sample (a run the writer repeats across samples counts as a habit), and the draft does not share an unusual amount of wording with any single sample. The last check compares the share of the draft's three-word sequences found in one sample with the share the writer's own pieces have in common with samples other than their own.

Comparing at equal length matters because several vocabulary statistics (type-token ratio, Guiraud, hapax ratio, Yule's K) vary with text length.

`report` also produces an HTML page with a principal component plot of the corpus pieces and the draft.

Details: [`skills/idiolect/references/how-it-works.md`](skills/idiolect/references/how-it-works.md).

## Corpus requirements

- Use only text you wrote without AI drafting or heavy outside editing. The profile reproduces whatever it is given.
- 5,000 words is the minimum. Measurements stabilize between 20,000 and 50,000 words.
- Style varies by genre. Name sample files by kind (`essay-...`, `email-...`); the skill then reads and scores against the samples of the same kind as the request using `--only`. A selection under 12,000 words is too small to give usable ranges, so `score` then measures against the whole corpus and says so. Fully separate profiles are also possible with `--profile essays`, `--profile emails`.
- Scanned PDFs need OCR first.

## Preparing samples

The profile should be computed from your own running prose and nothing else. Text that you did not compose, or that follows a fixed format, shifts the word, punctuation and sentence statistics. Remove the following before adding a sample. When samples are added through the skill, the model is instructed to do this cleanup and to report what it removed.

| Remove | Examples |
|---|---|
| Identifying and layout blocks | Name, date, course or department lines, letterheads, running heads, page numbers |
| Titles and headings | Document titles, section headings, subject lines |
| Quoted material | Block quotes, direct quotations from other people or sources, quoted email threads and forwarded messages |
| Citations and references | In-text citations in any style, footnote markers, footnotes and endnotes, bibliographies, reference lists |
| Email and message boilerplate | Greetings, sign-offs, signature blocks, legal disclaimers, "Sent from my phone" lines |
| Non-prose content | Tables, figure captions, lists of keywords, code, URLs, formulas |
| Other people's text | Co-authors' sections, comments or edits by reviewers, template wording |

Keep short quoted phrases that are part of your own sentence, and titles of works you mention in passing.

Add each text once. The same passage in two samples is counted twice and loosens the checks; `status` lists pairs of samples that share repeated passages. Remove labels and notes you added to describe a sample ("Context: ..."), since they are not part of the writing.

For a direct quotation inside one of your sentences, remove the whole sentence. Deleting only the quoted words leaves a fragment that distorts the sentence-length measurements.

Plain text files are the most reliable input. PDF export can lose spaces or paragraph breaks, so check the output of `idiolect.py status` for a plausible word count.

## MCP server (optional)


`mcp-server/server.py` exposes the engine as tools (`style_card`, `exemplars`, `score_draft`, `add_sample`, `corpus_status`). Requires `pip install mcp`. It runs locally over stdio. A chat client that only connects to remote MCP servers would need this hosted at a URL by the user, since it reads the user's own corpus; no hosted service is provided.

## Command line

The engine is one Python 3 file with no dependencies. PDF input uses `pypdf` if installed, otherwise the `pdftotext` command.

```
idiolect.py add <files or folders>      add samples and rebuild the profile
idiolect.py status                      list the samples
idiolect.py profile                     print the style profile
idiolect.py read --only essay           print the samples one page at a time
idiolect.py exemplars --about "topic"   print passages from the corpus
idiolect.py compare draft.txt --para 1  one paragraph of a draft beside real passages built like it
idiolect.py score draft.txt             verdict, distances and deviations
idiolect.py report draft.txt            HTML report with a PCA plot
idiolect.py pack --name my-style        bundle the engine and corpus as a skill
```

Options: `--only <names>` restricts `read`, `compare`, `score`, `report` and `exemplars` to the samples whose file names contain the given text (for a corpus that mixes kinds of writing), `--home <folder>` sets the corpus location, `--profile <name>` selects a named profile, `--json` gives machine-readable output for `score` and `profile`, `--threshold` and `--max-copy` adjust the pass criteria. `score --check` measures a text the user supplied without the reading requirement.

## Validation

Tested with 90,000 words of Mark Twain's *Life on the Mississippi* as the corpus and passages withheld from it as test text.

| Test text | Length | In range on all three measures |
|---|---|---|
| Withheld passages, same book | 300 words | 21 of 30 |
| Withheld passages, same book | 800 words | 11 of 14 |
| Jane Austen, *Pride and Prejudice* | 300 words | 5 of 30 |
| Jane Austen, *Pride and Prejudice* | 800 words | 2 of 30 |

These figures come from an earlier build with a 90th-percentile threshold on three measures and fewer measurements; they have not been rerun on the current one. The repository does not include the test texts.

## Limitations

- Short texts carry little statistical signal. As the table shows, a different author passes about one time in six at 300 words. Results are more reliable from about 500 words.
- With a 75th-percentile threshold on four measures, a large share of the writer's own text is rejected by construction. The threshold is a target for generated drafts, not a test of authorship.
- The statistics do not certify voice. In testing on a 33,000-word corpus, two generated essays that the writer judged unlike their work passed every measure, and a third draft written by close reading of the samples initially failed. Function-word, vocabulary, punctuation and sentence-length counts, and counts of sentence frames with the content words removed, all placed the rejected drafts inside the writer's own range. Register, diction and the way a sentence is built are carried by the reading and comparing steps, which depend on the model and cannot be verified by the script.
- Short prompts produce thin drafts. Because the skill may not add examples, facts or arguments, a few bullet points stretched to several hundred words come out as restatement, which reads differently from a writer who normally develops a point with examples. Supplying the examples, or a rough draft, gives a closer result.
- With a small or single-topic corpus, the phrase and vocabulary lists are dominated by topic words.
- A pass indicates statistical similarity on these measurements. It is not proof of authorship.
- Idiolect is not an AI-text detector and does not predict the output of any detector.
- It is intended for a person's own writing. Rules set by a school, employer or publication on AI assistance still apply.

## Development

```
python -m unittest discover tests
./build-release.sh        # rebuilds the packages in dist/
```

## License

MIT
