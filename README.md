# Idiolect

**Have an AI write in your style, and prove the match with statistics.**

Idiolect is a skill for Claude (and a kit for ChatGPT) that writes in one person's voice: yours. You give it samples of your own writing. It measures them, drafts with those measurements in view, scores every draft against your real writing, and revises until the draft is statistically at home in your work. You see only the finished piece.

An *idiolect* is the linguistics term for one person's unique way of using language.

## Quick start (Claude Code or Cowork)

1. **Install.** Run these two commands in Claude:
   ```
   /plugin marketplace add JCarterJohnson/idiolect
   /plugin install idiolect@idiolect
   ```
2. **Give it your writing.** Attach or point to a few things you wrote and say: *"Add these to my writing samples."* You can do this again whenever you have more.
3. **Ask.** *"Write this in my style: ..."* You get the finished piece. The measuring and revising happen in the background.

That is the whole setup. Using the Claude apps or ChatGPT instead? See [Install](#install).

## What it does

- **Learns from your writing.** Drop in PDFs, Word files, text or Markdown. Add more at any time; accuracy improves as the corpus grows.
- **Measures about 280 things** in your writing: function-word frequencies (Burrows' Delta), type-token ratio, Guiraud, hapax ratio, Yule's K, sentence length and variance, short and long sentence share, punctuation rates, contractions, Flesch-Kincaid, Gunning Fog, word length, syllables, character patterns, and recurring phrases.
- **Calibrates against you.** It compares pieces of your own writing with each other to learn how much *you* vary, and uses that as the pass mark. No arbitrary thresholds.
- **Drafts, scores, revises.** Measurements guide the first draft. The score then names the specific habits that are off ("you use 'however' 4 times per 1,000 words; the writer uses it 0.4 times") and the draft is revised until it passes.
- **Adds nothing of its own.** The AI supplies how things are said, never what is said. No opinions, facts, examples or conclusions you did not provide. Missing content is marked as a gap, not invented.
- **Does not plagiarize you.** Reusing your phrases is style; any run of seven or more words lifted from your samples is blocked.
- **Runs locally.** One Python file, standard library only. Your writing never leaves your machine unless you upload it somewhere yourself.

## Install

### Claude Code and Cowork (plugin)

```
/plugin marketplace add JCarterJohnson/idiolect
/plugin install idiolect@idiolect
```

Then say: *"Add these to my writing samples"* with some files, and after that *"Write this in my style: ..."*.

Samples are stored in `~/.idiolect` on your computer and picked up automatically every time. Nothing to configure.

### Claude apps (skill upload)

The Claude apps run skills in a sandbox with no permanent disk, so your samples have to travel inside the skill. Build that once:

```
python skills/idiolect/scripts/idiolect.py add path/to/your/writing/
python skills/idiolect/scripts/idiolect.py pack --name my-style --writer "Your Name"
```

Upload the resulting `my-style.zip` as a skill in Claude's settings. From then on, just ask it to write in your style. To add more samples later, run `add` and `pack` again and replace the skill. The zip contains your writing, so keep it private.

### ChatGPT (Custom GPT or Project)

1. Run the `add` command above. It creates `corpus.json` and `profile.json` in `~/.idiolect/profiles/default/`.
2. Create a Custom GPT or Project with Code Interpreter turned on.
3. Upload `skills/idiolect/scripts/idiolect.py`, `corpus.json` and `profile.json`.
4. Paste the instructions from [`chatgpt/INSTRUCTIONS.md`](chatgpt/INSTRUCTIONS.md).

Keep the GPT private, since it holds your writing.

### Any MCP client (optional)

`mcp-server/server.py` exposes the same engine as tools (`style_card`, `exemplars`, `score_draft`, `add_sample`, `corpus_status`). It needs `pip install mcp`.

## What makes a good corpus

- **Only your own unassisted writing.** If your samples were drafted or polished by AI, the profile learns that style and reproduces it.
- **More is better.** 5,000 words is the floor. 20,000 to 50,000 gives reliable measurements.
- **One kind of writing per profile.** Emails and essays differ. Use `--profile essays`, `--profile emails` and so on.

## Using the engine directly

```
idiolect.py add <files or folders>      add samples and rebuild the profile
idiolect.py status                      list the samples
idiolect.py profile                     print the style card
idiolect.py exemplars --about "topic"   print real passages for voice
idiolect.py score draft.txt             PASS or REVISE, with specific corrections
idiolect.py report draft.txt            HTML report with a style map (PCA)
idiolect.py pack --name my-style        bundle engine + your corpus as a personal skill
```

Add `--home <folder>` to keep a corpus somewhere specific, or `--json` on `score` and `profile` for machine-readable output.

## How it works

Read [`skills/idiolect/references/how-it-works.md`](skills/idiolect/references/how-it-works.md) for a plain-language explanation of every measurement, the calibration, and the limits.

In a test with Mark Twain's *Life on the Mississippi* as the corpus, 500-word passages held out from the same book passed, passages from Jane Austen did not, and a generic modern draft was sent back with corrections such as "share of long words is 27%; the writer averages 9.6%".

## Limits, stated plainly

- Statistics on short texts are noisy. Under 150 words the score is a rough guide; from about 500 words it is dependable.
- A pass means the draft is as close to your average as your own writing is, on these measurements. It is evidence of stylistic fidelity, not proof of authorship.
- Idiolect is not an AI-text detector and makes no claim about what any detector will report. It measures one thing: similarity to your writing.
- Use it for your own voice. Do not use it to pass off writing as someone else's, and follow the rules of any school, employer or publication about AI assistance.

## Development

```
python -m unittest discover tests
```

MIT licensed.
