# Idiolect

Idiolect is a skill, packaged as a plugin for Claude and for ChatGPT and Codex, that writes text in a specific person's style and checks each draft statistically against a corpus of that person's writing.

The name is the linguistics term for an individual's distinct way of using language.

## How it works

1. You supply samples of your own writing (PDF, Word, text, Markdown or HTML).
2. A script computes a style profile from the samples: about 280 measurements, each with a typical value and a normal range.
3. When asked to write, the model reads the profile and a few passages from the corpus, then drafts.
4. The script scores the draft against the corpus and lists the measurements that deviate most.
5. The model revises and rescores, up to four rounds, until the draft is within the writer's own range. Only the final text is shown.

The model controls wording only. The skill instructs it not to add opinions, facts, examples or conclusions that the user did not supply, and to mark missing content as `[[NEEDED: ...]]` instead of inventing it.

## Quick start (Claude Code or Cowork)

```
/plugin marketplace add JCarterJohnson/idiolect
/plugin install idiolect@idiolect
```

Then, in a conversation:

1. Attach or point to your writing and say "Add these to my writing samples."
2. Say "Write this in my style: ..."

Samples are stored in `~/.idiolect` on your machine and are read automatically on each use. Add more at any time; the profile is rebuilt on every addition.

## What is measured

| Category | Measurements |
|---|---|
| Function words | Rate per 1,000 words of about 250 function words and contractions, combined into Burrows' Delta |
| Vocabulary | Type-token ratio, root TTR (Guiraud), hapax legomena ratio, Yule's K, moving-average TTR, mean word length, share of long words |
| Sentence structure | Mean sentence length, standard deviation, share of short (8 words or fewer) and long (25 or more) sentences, share opening with a conjunction |
| Punctuation | Rates of commas, semicolons, colons, dashes, parentheses, question marks, exclamation marks, quotation marks, ellipses, contractions |
| Readability | Syllables per word, Flesch-Kincaid grade, Gunning Fog index |
| Character patterns | Character trigram frequency profile, compared by cosine distance |
| Phrases | Recurring two to five word sequences, word-pair overlap with the corpus, content words absent from the corpus |

## Scoring

A draft receives three distances from the writer's average: Burrows' Delta over function words, the mean absolute z-score over the other scalar measurements, and the cosine distance of character trigram profiles.

Thresholds are derived from the corpus, not fixed. The corpus is cut into pieces the same length as the draft, and each piece is measured against the remaining pieces (leave-one-out). This gives the distribution of distances that the writer's own text produces at that length. A draft is in range on a measure when its distance is at or below the 90th percentile of that distribution. The verdict is PASS when all three measures are in range and the draft contains no run of seven or more consecutive words copied from the corpus.

Comparing at equal length matters because several vocabulary statistics (type-token ratio, Guiraud, hapax ratio, Yule's K) vary with text length.

`report` also produces an HTML page with a principal component plot of the corpus pieces and the draft.

Details: [`skills/idiolect/references/how-it-works.md`](skills/idiolect/references/how-it-works.md).

## Corpus requirements

- Use only text you wrote without AI drafting or heavy outside editing. The profile reproduces whatever it is given.
- 5,000 words is the minimum. Measurements stabilize between 20,000 and 50,000 words.
- Style varies by genre. Keep separate profiles for different kinds of writing with `--profile essays`, `--profile emails`, and so on.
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

For a direct quotation inside one of your sentences, remove the whole sentence. Deleting only the quoted words leaves a fragment that distorts the sentence-length measurements.

Plain text files are the most reliable input. PDF export can lose spaces or paragraph breaks, so check the output of `idiolect.py status` for a plausible word count.

## Other installation targets

### Claude apps

Skills in the Claude apps run in a sandbox without persistent storage, so the corpus has to be bundled into the skill:

```
python skills/idiolect/scripts/idiolect.py add path/to/your/writing/
python skills/idiolect/scripts/idiolect.py pack --name my-style --writer "Your Name"
```

Upload the resulting `my-style.zip` as a skill in Claude's settings. To add samples later, run both commands again and replace the skill. The zip contains your writing.

### ChatGPT and Codex

The repository is also a plugin in OpenAI's format: `plugin.json` at the root, the skill under `skills/idiolect/`, and a marketplace catalog at `.agents/plugins/marketplace.json`. The skill file is the same one Claude uses.

```
codex plugin marketplace add JCarterJohnson/idiolect
```

Then install Idiolect from the plugin list in Codex or the ChatGPT desktop app and start a new chat. Workspace admins can instead import the repository as a marketplace from GitHub in the admin console.

Notes:

- The statistical check needs an environment that can run the bundled script. Codex can. OpenAI's documentation states that standard Chat does not currently run scripts bundled with plugins; there the skill can still draft from the style profile, and it is instructed to say that the draft was not scored.
- In Codex, samples are stored in `~/.idiolect` on your machine, as with Claude Code. Where no persistent disk is available, bundle the corpus with `pack` as described under "Claude apps".
- Custom GPTs are not supported. OpenAI retires them on December 11, 2026.
- This path follows OpenAI's published plugin format and has not yet been tested end to end in ChatGPT.

### MCP

`mcp-server/server.py` exposes the engine as tools (`style_card`, `exemplars`, `score_draft`, `add_sample`, `corpus_status`). Requires `pip install mcp`.

## Command line

The engine is one Python 3 file with no dependencies. PDF input uses `pypdf` if installed, otherwise the `pdftotext` command.

```
idiolect.py add <files or folders>      add samples and rebuild the profile
idiolect.py status                      list the samples
idiolect.py profile                     print the style profile
idiolect.py exemplars --about "topic"   print passages from the corpus
idiolect.py score draft.txt             verdict, distances and deviations
idiolect.py report draft.txt            HTML report with a PCA plot
idiolect.py pack --name my-style        bundle the engine and corpus as a skill
```

Options: `--home <folder>` sets the corpus location, `--profile <name>` selects a named profile, `--json` gives machine-readable output for `score` and `profile`, `--threshold` and `--max-copy` adjust the pass criteria.

## Validation

Tested with 90,000 words of Mark Twain's *Life on the Mississippi* as the corpus and passages withheld from it as test text.

| Test text | Length | In range on all three measures |
|---|---|---|
| Withheld passages, same book | 300 words | 21 of 30 |
| Withheld passages, same book | 800 words | 11 of 14 |
| Jane Austen, *Pride and Prejudice* | 300 words | 5 of 30 |
| Jane Austen, *Pride and Prejudice* | 800 words | 2 of 30 |

These figures come from an earlier build that had fewer vocabulary and readability measurements; they have not been rerun on the current one. The repository does not include the test texts.

## Limitations

- Short texts carry little statistical signal. As the table shows, a different author passes about one time in six at 300 words. Results are more reliable from about 500 words.
- With a 90th-percentile threshold on three measures, some of the writer's own text is rejected by construction.
- With a small or single-topic corpus, the phrase and vocabulary lists are dominated by topic words.
- A pass indicates statistical similarity on these measurements. It is not proof of authorship.
- Idiolect is not an AI-text detector and does not predict the output of any detector.
- It is intended for a person's own writing. Rules set by a school, employer or publication on AI assistance still apply.

## Development

```
python -m unittest discover tests
```

## License

MIT
