# Idiolect

Idiolect is a skill, packaged as a plugin for Claude and for ChatGPT and Codex, that writes text in a specific person's style and checks each draft statistically against a corpus of that person's writing.

The name is the linguistics term for an individual's distinct way of using language.

## How it works

1. You supply samples of your own writing (PDF, Word, text, Markdown or HTML).
2. A script computes a style profile from the samples: about 280 measurements, each with a typical value and a normal range.
3. When asked to write, the model reads the profile and the writer's samples (the whole corpus when it is small), then drafts in the manner of the samples closest in kind to the request.
4. The model compares the draft with a sample by reading, and revises for differences in diction, sentence construction and stance.
5. The script scores the draft against the corpus and lists the measurements that deviate most.
6. The model revises and rescores, up to four rounds. Only the final text is shown.

The samples are the only style authority. The skill instructs the model to disregard other style guidance, including its own defaults, while it is in use.

The samples supply style, not content. The skill instructs the model not to restate or paraphrase a sample, to ask when the request lacks content, and to revise by rewriting sentences, not by scripted substitutions.

The model controls wording only. The skill instructs it not to add opinions, facts, examples or conclusions that the user did not supply, and to mark missing content as `[[NEEDED: ...]]` instead of inventing it.

## Install

Idiolect needs an environment that can run code, because the measurements are computed by a script. It does not work in a plain chat without code execution.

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
| Vocabulary | Type-token ratio, root TTR (Guiraud), hapax legomena ratio, Yule's K, moving-average TTR, mean word length, share of long words |
| Sentence structure | Mean sentence length, standard deviation, share of short (8 words or fewer) and long (25 or more) sentences, share opening with a conjunction |
| Punctuation | Rates of commas, semicolons, colons, dashes, parentheses, question marks, exclamation marks, quotation marks, ellipses, contractions |
| Readability | Syllables per word, Flesch-Kincaid grade, Gunning Fog index |
| Character patterns | Character trigram frequency profile, compared by cosine distance |
| Phrases | Recurring two to five word sequences, word-pair overlap with the corpus, content words absent from the corpus |

## Scoring

A draft receives four measures of distance from the writer: Burrows' Delta over function words, the mean absolute z-score over the other scalar measurements, the cosine distance of character trigram profiles, and a weighted count of measurements that fall outside the writer's usual (10th to 90th percentile) range.

Thresholds are derived from the corpus, not fixed. The corpus is cut into pieces the same length as the draft, and each piece is measured against the remaining pieces (leave-one-out). This gives the distribution of distances that the writer's own text produces at that length. A draft is in range on a measure when its distance is at or below the 75th percentile of that distribution. The verdict is PASS when all four measures are in range, no frequently used feature lies beyond the most extreme value found in any piece of the corpus, the draft contains no run of six or more consecutive words copied from the corpus, and the draft does not share an unusual amount of wording with any single sample. The last check compares the share of the draft's three-word sequences found in one sample with the share the writer's own pieces have in common with samples other than their own.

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
idiolect.py exemplars --about "topic"   print passages from the corpus
idiolect.py score draft.txt             verdict, distances and deviations
idiolect.py report draft.txt            HTML report with a PCA plot
idiolect.py pack --name my-style        bundle the engine and corpus as a skill
```

Options: `--only <names>` restricts `score`, `report` and `exemplars` to the samples whose file names contain the given text (for a corpus that mixes kinds of writing), `--home <folder>` sets the corpus location, `--profile <name>` selects a named profile, `--json` gives machine-readable output for `score` and `profile`, `--threshold` and `--max-copy` adjust the pass criteria.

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
- These statistics are necessary but not sufficient. A draft can be within range on every measure and still not read like the writer: on a 12,000-word test corpus, a generated essay that the writer judged unlike their work scored closer to the corpus average than most of the writer's own held-out pieces. Register, diction and argument habits are carried by the reading steps in the skill, and the statistics do not measure them.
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
