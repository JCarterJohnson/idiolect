#!/usr/bin/env python3
"""Idiolect: measure how closely a draft matches one writer's own style.

Standard library only. PDF reading uses pypdf if installed, else the
`pdftotext` command. Run `python idiolect.py --help` for commands.
"""
import argparse
import datetime
import hashlib
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from collections import Counter

VERSION = "0.4.0"

FUNCTION_WORDS = """
a about above after again against all almost also although always am among an and
another any anyone anything are around as at back be because been before being below
between both but by can cannot could did do does doing done down during each either
else enough even ever every everyone everything few for from further had has have
having he her here hers herself him himself his how however i if in indeed instead
into is it its itself just least less like many may maybe me might mine more most
much must my myself neither never no nobody none nor not nothing now of off often on
once one only onto or other others our ours ourselves out over own perhaps quite
rather really same shall she should since so some someone something sometimes still
such than that the their theirs them themselves then there these they this those
though through thus to too toward under until up upon us very was we well were what
when where whether which while who whom whose why will with within without would yet
you your yours yourself actually basically certainly definitely especially
essentially generally honestly literally mostly nearly obviously probably simply
usually already anyway therefore moreover furthermore nevertheless otherwise
meanwhile overall i'm i've i'll i'd it's that's there's don't doesn't didn't can't
won't wouldn't couldn't shouldn't isn't aren't wasn't weren't you're you've you'll
we're we've they're they've let's what's he's she's haven't hasn't
""".split()
FW_SET = set(FUNCTION_WORDS)

# name -> (plain-language label, unit, group)
STYLE = {
    "ttr": ("type-token ratio (distinct words / all words)", "%", "Vocabulary"),
    "guiraud": ("root type-token ratio (Guiraud)", "", "Vocabulary"),
    "hapax": ("words used only once (hapax legomena)", "% of words", "Vocabulary"),
    "yule_k": ("Yule's K (how much words get repeated)", "", "Vocabulary"),
    "mattr": ("vocabulary variety (distinct words per 50)", "%", "Vocabulary"),
    "word_len_mean": ("average word length", "letters", "Vocabulary"),
    "long_word_share": ("share of long words (8+ letters)", "%", "Vocabulary"),
    "very_long_share": ("share of very long words (10+ letters)", "%", "Vocabulary"),
    "adverb_ly": ("adverbs ending in -ly", "per 1,000 words", "Vocabulary"),
    "repeat_share": ("content words repeated from the two sentences before", "%", "Vocabulary"),
    "sent_len_mean": ("average sentence length", "words", "Sentence structure"),
    "sent_len_sd": ("variation in sentence length", "words", "Sentence structure"),
    "sent_short_share": ("share of short sentences (8 words or fewer)", "%", "Sentence structure"),
    "sent_long_share": ("share of long sentences (25 words or more)", "%", "Sentence structure"),
    "sent_brief_share": ("share of sentences of 12 words or fewer", "%", "Sentence structure"),
    "opener_comma_share": ("sentences opening with a word or short phrase set off by a comma", "%", "Sentence structure"),
    "opener_conj_share": ("sentences opening with And/But/So/Or/Yet/Because", "%", "Sentence structure"),
    "comma": ("commas", "per 1,000 words", "Punctuation"),
    "semicolon": ("semicolons", "per 1,000 words", "Punctuation"),
    "colon": ("colons", "per 1,000 words", "Punctuation"),
    "dash": ("dashes", "per 1,000 words", "Punctuation"),
    "paren": ("parentheses", "per 1,000 words", "Punctuation"),
    "question": ("question marks", "per 1,000 words", "Punctuation"),
    "exclaim": ("exclamation marks", "per 1,000 words", "Punctuation"),
    "quote": ("quotation marks", "per 1,000 words", "Punctuation"),
    "ellipsis": ("ellipses", "per 1,000 words", "Punctuation"),
    "contractions": ("contractions", "per 1,000 words", "Punctuation"),
    "syllables": ("average syllables per word", "", "Readability"),
    "flesch_kincaid": ("Flesch-Kincaid grade level", "", "Readability"),
    "gunning_fog": ("Gunning Fog index", "", "Readability"),
}
GROUPS = ["Vocabulary", "Sentence structure", "Punctuation", "Readability"]
OPENER_CONJ = {"and", "but", "so", "or", "yet", "because", "also", "then"}
S_CONTRACTIONS = {"it's", "that's", "there's", "what's", "he's", "she's", "let's",
                  "who's", "here's", "how's", "where's"}
WORD_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")  # letters in any script, so "Māori" and "naïveté" stay whole
ABBR_RE = re.compile(r"\b(Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|U\.S|No|Fig|Inc|Ltd|Co)\.")
SENT_RE = re.compile(r"(?<=[.!?][\"')\]])\s+(?=[\"'(\[]?[A-Z0-9])|(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])")
OPEN_COMMA_RE = re.compile(r"^\W*(?:[\w'\u2019-]+\s+){0,3}[\w'\u2019-]+,")
TEXT_EXT = {".txt", ".text", ".md", ".markdown", ".html", ".htm", ".pdf", ".docx"}


def die(msg):
    sys.exit("idiolect: " + msg)


# ---------------------------------------------------------------- text intake

def read_pdf(path):
    try:
        import pypdf
        return "\n\n".join((p.extract_text() or "") for p in pypdf.PdfReader(path).pages)
    except ImportError:
        pass
    if shutil.which("pdftotext"):
        out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True)
        return out.stdout.decode("utf-8", "replace")
    die("cannot read PDFs here. Install pypdf (`pip install pypdf`) or save the file as .txt.")


def read_docx(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    paras = []
    for p in xml.split("</w:p>"):
        t = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
        if t.strip():
            paras.append(html.unescape(t))
    return "\n\n".join(paras)


def strip_markdown(t):
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"^\s{0,3}(#{1,6}|>|[-*+]|\d+\.)\s+", "", t, flags=re.M)
    return re.sub(r"[*_`]{1,3}", "", t)


def extract(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        raw = read_pdf(path)
    elif ext == ".docx":
        raw = read_docx(path)
    else:
        with open(path, encoding="utf-8", errors="replace") as f:
            raw = f.read()
        if ext in (".md", ".markdown"):
            raw = strip_markdown(raw)
        elif ext in (".html", ".htm"):
            raw = html.unescape(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", raw, flags=re.S))
    return clean(raw)


def clean(t):
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = t.replace("\r", "").replace(" ", " ").replace("­", "")
    t = re.sub(r"(\w)-\n(?=[a-z])", r"\1", t)
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", t)]
    return "\n\n".join(p for p in paras if p)


def tokens(text):
    return WORD_RE.findall(text.lower())


def sentences(text):
    """List of (sentence text, word list)."""
    out = []
    for para in text.split("\n\n"):
        guarded = ABBR_RE.sub(lambda m: m.group(0).replace(".", "\x00"), para)
        for s in SENT_RE.split(guarded):
            s = s.replace("\x00", ".").strip()
            w = tokens(s)
            if w:
                out.append((s, w))
    return out


# ------------------------------------------------------------------- features

def syllables(w):
    w = w.replace("'", "")
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def features(sents):
    words = [w for _, ws in sents for w in ws]
    n = len(words) or 1
    text = " ".join(t for t, _ in sents)
    c = Counter(words)
    f = {"fw:" + w: 1000.0 * c[w] / n for w in FUNCTION_WORDS}
    lens = [len(ws) for _, ws in sents] or [0]
    m = sum(lens) / len(lens)
    f["sent_len_mean"] = m
    f["sent_len_sd"] = math.sqrt(sum((x - m) ** 2 for x in lens) / len(lens))
    f["sent_short_share"] = 100.0 * sum(x <= 8 for x in lens) / len(lens)
    f["sent_long_share"] = 100.0 * sum(x >= 25 for x in lens) / len(lens)
    wl = [len(w.replace("'", "")) for w in words] or [0]
    f["word_len_mean"] = sum(wl) / len(wl)
    f["long_word_share"] = 100.0 * sum(x >= 8 for x in wl) / len(wl)
    k = 1000.0 / n
    f["comma"] = k * text.count(",")
    f["semicolon"] = k * text.count(";")
    f["colon"] = k * text.count(":")
    f["dash"] = k * len(re.findall(r"—|–|--|\s-\s", text))
    f["paren"] = k * text.count("(")
    f["question"] = k * text.count("?")
    f["exclaim"] = k * text.count("!")
    f["quote"] = k * text.count('"') / 2
    f["ellipsis"] = k * len(re.findall(r"\.\.\.|…", text))
    f["contractions"] = k * sum(1 for w in words if "'" in w and (not w.endswith("'s") or w in S_CONTRACTIONS))
    win = 50
    if len(words) <= win:
        f["mattr"] = 100.0 * len(set(words)) / n
    else:
        cc = Counter(words[:win])
        tot = len(cc)
        for i in range(win, len(words)):
            a, b = words[i - win], words[i]
            cc[b] += 1
            cc[a] -= 1
            if not cc[a]:
                del cc[a]
            tot += len(cc)
        f["mattr"] = 100.0 * tot / (len(words) - win + 1) / win
    f["ttr"] = 100.0 * len(c) / n
    f["guiraud"] = len(c) / math.sqrt(n)
    f["hapax"] = 100.0 * sum(1 for v in c.values() if v == 1) / n
    f["yule_k"] = 1e4 * (sum(v * v for v in c.values()) - n) / (n * n)
    syl = [syllables(w) for w in words] or [1]
    f["syllables"] = sum(syl) / n
    f["flesch_kincaid"] = 0.39 * m + 11.8 * f["syllables"] - 15.59
    f["gunning_fog"] = 0.4 * (m + 100.0 * sum(x >= 3 for x in syl) / n)
    f["very_long_share"] = 100.0 * sum(x >= 10 for x in wl) / len(wl)
    f["adverb_ly"] = k * sum(1 for w in words if len(w) > 4 and w.endswith("ly"))
    f["sent_brief_share"] = 100.0 * sum(x <= 12 for x in lens) / len(lens)
    f["opener_comma_share"] = 100.0 * sum(bool(OPEN_COMMA_RE.match(t)) for t, _ in sents) / max(1, len(sents))
    rep_n = rep_d = 0
    for i, (_, ws) in enumerate(sents):
        prev = {w for _, pw in sents[max(0, i - 2):i] for w in pw if content(w)}
        cw = [w for w in ws if content(w)]
        rep_n += sum(w in prev for w in cw)
        rep_d += len(cw)
    f["repeat_share"] = 100.0 * rep_n / max(1, rep_d)
    f["opener_conj_share"] = 100.0 * sum(ws[0] in OPENER_CONJ for _, ws in sents) / max(1, len(sents))
    return f


FW_KEYS = ["fw:" + w for w in FUNCTION_WORDS]
STYLE_KEYS = list(STYLE)
ALL_KEYS = FW_KEYS + STYLE_KEYS


def trigrams(sents):
    t = " " + re.sub(r"\s+", " ", " ".join(s for s, _ in sents).lower()) + " "
    return Counter(t[i:i + 3] for i in range(len(t) - 2))


def chunk(sents, target):
    """Cut a sentence stream into pieces of about `target` words."""
    out, cur, n = [], [], 0
    for s in sents:
        cur.append(s)
        n += len(s[1])
        if n >= target:
            out.append(cur)
            cur, n = [], 0
    if cur:
        if n >= 0.6 * target or not out:
            out.append(cur)
        else:
            out[-1].extend(cur)
    return out


def pct(sorted_vals, q):
    if not sorted_vals:
        return 0.0
    i = (len(sorted_vals) - 1) * q / 100.0
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)


def rank(sorted_vals, x):
    """Percent of values at or below x."""
    return 100.0 * sum(v <= x for v in sorted_vals) / max(1, len(sorted_vals))


FLOOR = 1.0


def sd_floor(key, mean, sd, chunk_words):
    if key.startswith("fw:"):
        return max(sd, FLOOR * 1000.0 / chunk_words)  # one occurrence
    if STYLE[key][1] == "per 1,000 words":
        return max(sd, 1000.0 / chunk_words)  # one occurrence, so a mark the writer never uses cannot blow up the score
    return max(sd, 0.05 * abs(mean), 0.5)


DELTA_WORDS = len(FUNCTION_WORDS)  # Burrows' Delta runs over every glue word; fewer discriminated worse in testing


def distances(f, mean, sd, chunk_words, delta_keys):
    def avg_z(keys):
        return sum(abs(f[k] - mean[k]) / sd_floor(k, mean[k], sd[k], chunk_words) for k in keys) / len(keys)
    out = {"delta": avg_z(delta_keys), "rhythm": avg_z(STYLE_KEYS)}
    for g in GROUPS:
        out[g] = avg_z([k for k in STYLE_KEYS if STYLE[k][2] == g])
    return out


class Baseline:
    """The writer's corpus cut to a given piece size, with leave-one-out calibration."""

    def __init__(self, corpus, target):
        self.sents = [s for d in corpus["docs"] for s in sentences(d["text"])]
        self.words = [w for _, ws in self.sents for w in ws]
        total = len(self.words)
        self.target = int(max(120, min(target, total // 10)))
        self.chunks = chunk(self.sents, self.target)
        n = len(self.chunks)
        if n < 6:
            die("the corpus is too small to calibrate against (%d words). Add more writing; "
                "aim for 5,000 words at the very least, 20,000+ for reliable results." % total)
        self.feats = [features(c) for c in self.chunks]
        s1 = {k: sum(f[k] for f in self.feats) for k in ALL_KEYS}
        s2 = {k: sum(f[k] ** 2 for f in self.feats) for k in ALL_KEYS}
        self.mean = {k: s1[k] / n for k in ALL_KEYS}
        self.sd = {k: math.sqrt(max(0.0, s2[k] / n - self.mean[k] ** 2)) for k in ALL_KEYS}
        self.delta_keys = sorted(FW_KEYS, key=lambda k: -self.mean[k])[:DELTA_WORDS]
        # character trigram profile
        self.tri = [trigrams(c) for c in self.chunks]
        self.tri_total = Counter()
        for t in self.tri:
            self.tri_total.update(t)
        self.tri_norm2 = sum(v * v for v in self.tri_total.values())
        # vocabulary: in how many pieces does each word appear
        self.vocab = Counter()
        for c in self.chunks:
            self.vocab.update({w for _, ws in c for w in ws})
        # leave-one-out: how far is each piece of the writer from the rest of the writer
        own = {k: [] for k in ["delta", "rhythm", "chargram", "unfamiliar", "phrases"] + GROUPS}
        self.bigrams = Counter(g for _, ws in self.sents for g in zip(ws, ws[1:]))
        for i, f in enumerate(self.feats):
            m = {k: (s1[k] - f[k]) / (n - 1) for k in ALL_KEYS}
            sd = {k: math.sqrt(max(0.0, (s2[k] - f[k] ** 2) / (n - 1) - m[k] ** 2)) for k in ALL_KEYS}
            for k, v in distances(f, m, sd, self.target, self.delta_keys).items():
                own[k].append(v)
            bg = Counter(g for _, ws in self.chunks[i] for g in zip(ws, ws[1:]))
            own["phrases"].append(100.0 * sum(v for g, v in bg.items() if self.bigrams[g] - v >= 3) / max(1, sum(bg.values())))
            t = self.tri[i]
            dot = sum(v * self.tri_total[g] for g, v in t.items())
            tt = sum(v * v for v in t.values())
            rest2 = self.tri_norm2 - 2 * dot + tt
            own["chargram"].append(1 - (dot - tt) / math.sqrt(tt * rest2) if tt and rest2 > 0 else 1.0)
            cw = [w for _, ws in self.chunks[i] for w in ws if content(w)]
            own["unfamiliar"].append(100.0 * sum(self.vocab[w] == 1 for w in cw) / max(1, len(cw)))
        # usual range of every measurement, and how many measurements each piece has outside it
        self.band, self.span = {}, {}
        for k in ALL_KEYS:
            col = sorted(f[k] for f in self.feats)
            self.band[k] = (pct(col, 10), pct(col, 90))
            self.span[k] = (col[0], col[-1])
        own["outside"] = [self.outside(f) for f in self.feats]
        self.own = {k: sorted(v) for k, v in own.items()}

    def outside(self, f):
        """Count of common measurements outside the writer's usual range, weighted toward frequent ones."""
        n = 0.0
        for k in ALL_KEYS:
            lo, hi = self.band[k]
            if lo <= f[k] <= hi:
                continue
            gap = (lo - f[k]) if f[k] < lo else (f[k] - hi)
            n += min(3.0, gap / sd_floor(k, self.mean[k], self.sd[k], self.target))
        return n

    def chargram(self, sents):
        t = trigrams(sents)
        dot = sum(v * self.tri_total[g] for g, v in t.items())
        tt = sum(v * v for v in t.values())
        return 1 - dot / math.sqrt(tt * self.tri_norm2) if tt else 1.0


def content(w):
    return len(w) >= 4 and w not in FW_SET and "'" not in w


def grams3(words):
    return [g for g in zip(words, words[1:], words[2:]) if any(content(w) for w in g)]


def lean(corpus, baseline, draft_words):
    """How much of the draft's three-word sequences come from one single sample, against the writer's norm."""
    docs = [(d["name"], set(grams3(tokens(d["text"])))) for d in corpus["docs"]]
    if len(docs) < 3:
        return None
    def top(g, skip=None):
        if not g:
            return 0.0, ""
        return max((100.0 * sum(x in ds for x in g) / len(g), name) for name, ds in docs if ds is not skip)
    # the writer's own norm: pieces of each sample, cut to the draft's length, against every other sample
    own, size = [], max(60, len(draft_words))
    for i, d in enumerate(corpus["docs"]):
        w = tokens(d["text"])
        cuts = [w[j:j + size] for j in range(0, len(w), size)]
        cuts = [c for c in cuts if len(c) >= 0.6 * size] or [w]
        own.extend(top(grams3(c), docs[i][1])[0] for c in cuts)
    own.sort()
    share, name = top(grams3(draft_words))
    limit = 3.0 * pct(own, 75) + 3.0   # the upper quartile, so repeated passages in the corpus cannot raise it
    return {"sample": name, "share": round(share, 1), "writer_typical": round(pct(own, 50), 1),
            "limit": round(limit, 1), "flag": share > limit}


def repeats(corpus, n=8, least=25):
    """Pairs of samples that share repeated passages (the same text added twice, or a quoted source)."""
    sets = [(d["name"], {tuple(w[i:i + n]) for i in range(len(w) - n + 1)})
            for d in corpus["docs"] for w in [tokens(d["text"])]]
    out = []
    for i, (a, ga) in enumerate(sets):
        for b, gb in sets[i + 1:]:
            k = len(ga & gb)
            if k >= least:
                out.append((a, b, k + n - 1))
    return sorted(out, key=lambda x: -x[2])


def repeats_note(corpus):
    r = repeats(corpus)
    if not r:
        return ""
    L = ["", "REPEATED TEXT: these samples contain the same passages. Text counted twice distorts the profile; "
             "remove it from one of each pair and rebuild."]
    L += ["  about %d words: %s and %s" % (k, a, b) for a, b, k in r[:10]]
    return "\n".join(L)


def copied_runs(draft_words, docs_words, n):
    """Runs of n or more words found in the samples. A run the writer repeats across samples is a habit, not a copy."""
    seen = Counter()
    for w in docs_words:
        seen.update({tuple(w[i:i + n]) for i in range(len(w) - n + 1)})
    grams = {g for g, k in seen.items() if k == 1}
    runs, i = [], 0
    while i <= len(draft_words) - n:
        if tuple(draft_words[i:i + n]) in grams:
            j = i + 1
            while j <= len(draft_words) - n and tuple(draft_words[j:j + n]) in grams:
                j += 1
            runs.append(" ".join(draft_words[i:j + n - 1]))
            i = j + n - 1
        else:
            i += 1
    return runs


def score(corpus, text, threshold=75.0, max_copy=6, full_corpus=None):
    sents = sentences(text)
    words = [w for _, ws in sents for w in ws]
    if len(words) < 40:
        die("the draft is too short to measure (%d words). Style statistics need about 100+ words." % len(words))
    b = Baseline(corpus, len(words))
    f = features(sents)
    dist = distances(f, b.mean, b.sd, b.target, b.delta_keys)
    vals = {"delta": dist["delta"], "rhythm": dist["rhythm"], "chargram": b.chargram(sents), "outside": b.outside(f)}
    labels = {"delta": "Function words (Burrows' Delta)",
              "rhythm": "Structure, vocabulary, punctuation",
              "chargram": "Character patterns",
              "outside": "Habits outside the usual range"}
    breakdown = {g: {"value": round(dist[g], 3), "writer_median": round(pct(b.own[g], 50), 3),
                     "writer_limit": round(pct(b.own[g], threshold), 3),
                     "status": "in range" if rank(b.own[g], dist[g]) <= threshold else "high"} for g in GROUPS}
    bg = [g for _, ws in sents for g in zip(ws, ws[1:])]
    overlap = 100.0 * sum(b.bigrams[g] >= 3 for g in bg) / max(1, len(bg))
    metrics, ok = {}, all(x["status"] == "in range" for x in breakdown.values())
    for k, v in vals.items():
        r = rank(b.own[k], v)
        status = "in range" if r <= threshold else ("edge" if r <= 98 else "out of range")
        ok = ok and r <= threshold
        metrics[k] = {"label": labels[k], "value": round(v, 3),
                      "writer_median": round(pct(b.own[k], 50), 3),
                      "writer_limit": round(pct(b.own[k], threshold), 3),
                      "percentile": round(r, 1), "status": status}
    fixes = []
    for k in ALL_KEYS:
        col = sorted(x[k] for x in b.feats)
        z = (f[k] - b.mean[k]) / sd_floor(k, b.mean[k], b.sd[k], b.target)
        lo, hi = pct(col, 10), pct(col, 90)
        if abs(z) < 1.5 or lo <= f[k] <= hi:
            continue
        if k.startswith("fw:"):
            name, unit = 'the word "%s"' % k[3:], "per 1,000 words"
        else:
            name, unit = STYLE[k][:2]
        fixes.append({"feature": name, "unit": unit, "draft": round(f[k], 2),
                      "writer_typical": round(b.mean[k], 2),
                      "writer_range": [round(lo, 2), round(hi, 2)],
                      "z": round(z, 2), "direction": "less" if z > 0 else "more"})
    fixes.sort(key=lambda x: -abs(x["z"]))
    extremes = []
    for k in ALL_KEYS:
        if k.startswith("fw:") and b.mean[k] < 3.0:
            continue  # rare words are too noisy to gate on
        lo, hi = b.span[k]
        slack = 0.1 * (hi - lo)
        if f[k] < lo - slack or f[k] > hi + slack:
            name = 'the word "%s"' % k[3:] if k.startswith("fw:") else STYLE[k][0]
            extremes.append({"feature": name, "draft": round(f[k], 2), "writer_min": round(lo, 2),
                             "writer_max": round(hi, 2), "direction": "less" if f[k] > hi else "more"})
    cw = [w for w in words if content(w)]
    unknown = [w for w in dict.fromkeys(cw) if w not in b.vocab]
    unf = 100.0 * sum(w not in b.vocab for w in cw) / max(1, len(cw))
    whole = full_corpus or corpus
    runs = copied_runs(words, [tokens(d["text"]) for d in whole["docs"]], max_copy)
    leaning = lean(whole, Baseline(whole, len(words)) if full_corpus else b, words)
    notes = []
    if len(words) < 150:
        notes.append("Short draft: statistics on under 150 words are noisy, so treat results as rough.")
    if len(words) > b.target * 1.5:
        notes.append("The draft is longer than the calibration pieces (%d words), so it will look "
                     "slightly closer than a fair comparison. Add more writing samples to fix this." % b.target)
    if len(b.words) < 20000:
        notes.append("Corpus has %d words. Results firm up noticeably past 20,000." % len(b.words))
    return {
        "verdict": "PASS" if ok and not runs and not extremes and not (leaning and leaning["flag"]) else "REVISE",
        "leaning_on_one_sample": leaning,
        "beyond_writer_extremes": extremes,
        "draft_words": len(words),
        "calibration": {"piece_words": b.target, "pieces": len(b.chunks), "corpus_words": len(b.words),
                        "threshold_percentile": threshold},
        "metrics": metrics,
        "breakdown": breakdown,
        "phrase_overlap": {"rate": round(overlap, 1), "writer_typical": round(pct(b.own["phrases"], 50), 1),
                           "writer_low": round(pct(b.own["phrases"], 10), 1)},
        "fixes": fixes[:12],
        "unfamiliar_words": {"rate": round(unf, 1),
                             "writer_typical": round(pct(b.own["unfamiliar"], 50), 1),
                             "writer_limit": round(pct(b.own["unfamiliar"], 90), 1),
                             "words": unknown[:40]},
        "copied_runs": runs,
        "notes": notes,
    }


def render_score(r):
    L = ["VERDICT: %s   (%d-word draft, measured against %d pieces of about %d words from a %d-word corpus)" % (
        r["verdict"], r["draft_words"], r["calibration"]["pieces"], r["calibration"]["piece_words"],
        r["calibration"]["corpus_words"]), ""]
    L.append("Distance from the writer's average. Lower is closer. The limit is where %d%% of the "
             "writer's own pieces fall." % r["calibration"]["threshold_percentile"])
    for m in r["metrics"].values():
        L.append("  %-36s %.3f   writer median %.3f, limit %.3f   -> %s" % (
            m["label"], m["value"], m["writer_median"], m["writer_limit"], m["status"].upper()))
    L.append("  The second measure by category. Each must be in range as well:")
    for g, m in r["breakdown"].items():
        L.append("    %-34s %.3f   writer median %.3f, limit %.3f   -> %s" % (
            g, m["value"], m["writer_median"], m["writer_limit"], m["status"]))
    po = r["phrase_overlap"]
    L += ["", "Phrase overlap: %.1f%% of the draft's word pairs are pairs the writer uses repeatedly "
              "(the writer's own pieces: typically %.1f%%, rarely below %.1f%%)." % (po["rate"], po["writer_typical"], po["writer_low"])]
    if r["copied_runs"]:
        L += ["", "COPIED FROM THE SAMPLES (rewrite these, reuse of short phrases is fine, long runs are not):"]
        L += ['  "%s"' % x for x in r["copied_runs"]]
    ln = r.get("leaning_on_one_sample")
    if ln and ln["flag"]:
        L += ["", "TOO CLOSE TO ONE SAMPLE: %.1f%% of the draft's three-word sequences also occur in %s (the writer's own "
                  "pieces share about %.1f%% with any other sample; limit %.1f%%). This draft restates that sample. Write it "
                  "again from the user's content, without that sample open." % (ln["share"], ln["sample"], ln["writer_typical"], ln["limit"])]
    if r["beyond_writer_extremes"]:
        L += ["", "BEYOND ANYTHING IN THE SAMPLES (the writer has no piece of this length that goes this far; fix these first):"]
        for x in r["beyond_writer_extremes"]:
            L.append("  use %s: %s is %s in the draft; across the writer's pieces it runs from %s to %s" % (
                x["direction"].upper(), x["feature"], x["draft"], x["writer_min"], x["writer_max"]))
    if r["fixes"]:
        L += ["", "Biggest differences from the writer, largest first:"]
        for x in r["fixes"]:
            L.append("  use %s: %s is %s %s in the draft; the writer averages %s (usual range %s to %s)" % (
                x["direction"].upper(), x["feature"], x["draft"], x["unit"], x["writer_typical"],
                x["writer_range"][0], x["writer_range"][1]))
    u = r["unfamiliar_words"]
    L += ["", "Words the writer has never used in the samples: %.1f%% of content words "
              "(the writer's own pieces: typically %.1f%%, up to %.1f%%)." % (u["rate"], u["writer_typical"], u["writer_limit"])]
    if u["words"]:
        L.append("  " + ", ".join(u["words"]))
        L.append("  Keep the ones the topic requires. Swap the rest for words the writer does use.")
    L += [""] + ["Note: " + n for n in r["notes"]]
    return "\n".join(L).rstrip()


# -------------------------------------------------------------------- profile

DULL = {"the", "a", "an", "of", "to", "in", "and", "is", "was"}


def phrases(corpus, limit=60):
    counts, docs = Counter(), {}
    total = 0
    for di, d in enumerate(corpus["docs"]):
        for _, ws in sentences(d["text"]):
            total += len(ws)
            for n in (2, 3, 4, 5):
                for i in range(len(ws) - n + 1):
                    g = tuple(ws[i:i + n])
                    if n < 4 and all(w in FW_SET for w in g):
                        continue
                    if n == 2 and (g[0] in DULL or g[1] in DULL):
                        continue
                    counts[g] += 1
                    docs.setdefault(g, set()).add((di, total // 1000))
    need = max(3, total // 15000)
    spread = max(2, total // 20000)  # must recur across the corpus, not inside one passage
    ndocs = 2 if len(corpus["docs"]) >= 3 else 1  # a phrase from a single document is topic, not habit
    keep = {g: c for g, c in counts.items()
            if c >= need and len(docs[g]) >= spread and len({d for d, _ in docs[g]}) >= ndocs}
    out = []
    for g, c in keep.items():
        n = len(g)
        covered = any(len(h) > n and keep[h] >= 0.7 * c and
                      any(h[i:i + n] == g for i in range(len(h) - n + 1)) for h in keep if len(h) == n + 1)
        if not covered:
            out.append((c * (n - 1), " ".join(g), c))
    out.sort(reverse=True)
    return [{"phrase": p, "count": c, "per_10k_words": round(10000.0 * c / max(1, total), 1)}
            for _, p, c in out[:limit]]


def build_profile(corpus):
    b = Baseline(corpus, 300)
    style = {}
    for k in STYLE_KEYS:
        col = sorted(f[k] for f in b.feats)
        style[k] = {"label": STYLE[k][0], "unit": STYLE[k][1], "group": STYLE[k][2], "typical": round(b.mean[k], 2),
                    "range": [round(pct(col, 10), 2), round(pct(col, 90), 2)]}
    fw = sorted(((b.mean[k], k[3:]) for k in FW_KEYS), reverse=True)
    wc = Counter(b.words)
    openers = Counter(ws[0] for _, ws in b.sents)
    openers2 = Counter(" ".join(ws[:2]) for _, ws in b.sents if len(ws) > 2)
    ns = len(b.sents)
    lens = [len(ws) for _, ws in b.sents]
    hist = [("1-5", 1, 5), ("6-10", 6, 10), ("11-15", 11, 15), ("16-20", 16, 20), ("21-30", 21, 30),
            ("31-40", 31, 40), ("41+", 41, 10 ** 6)]
    return {
        "idiolect_version": VERSION,
        "built": datetime.date.today().isoformat(),
        "documents": len(corpus["docs"]),
        "words": len(b.words),
        "style": style,
        "sentence_length_mix": {name: round(100.0 * sum(lo <= x <= hi for x in lens) / ns, 1) for name, lo, hi in hist},
        "function_words_per_1000": {w: round(m, 2) for m, w in fw[:60]},
        "function_words_never_used": [w for m, w in fw if m == 0],
        "signature_phrases": phrases(corpus),
        "sentence_openers": [{"opener": w, "share_pct": round(100.0 * c / ns, 1)} for w, c in openers.most_common(15)],
        "two_word_openers": [{"opener": w, "share_pct": round(100.0 * c / ns, 1)} for w, c in openers2.most_common(15)],
        "favorite_words": [w for w, c in wc.most_common(400) if content(w)][:80],
    }


def render_profile(p):
    L = ["# Style card", "",
         "Built %s from %d documents, %d words." % (p["built"], p["documents"], p["words"]), "",
         "## Measurements on 300-word pieces (typical, with the usual range)"]
    for s in p["style"].values():
        L.append("- %s: %s %s (%s to %s)" % (s["label"], s["typical"], s["unit"], s["range"][0], s["range"][1]))
    L += ["", "## Sentence length mix (percent of sentences by word count)",
          ", ".join("%s: %s%%" % kv for kv in p["sentence_length_mix"].items()),
          "", "## How sentences open",
          ", ".join("%s (%s%%)" % (o["opener"], o["share_pct"]) for o in p["sentence_openers"]),
          ", ".join("%s (%s%%)" % (o["opener"], o["share_pct"]) for o in p["two_word_openers"]),
          "", "## Glue words, uses per 1,000 words",
          ", ".join("%s %s" % kv for kv in list(p["function_words_per_1000"].items())[:30]),
          "", "## Glue words this writer never uses",
          ", ".join(p["function_words_never_used"]) or "(none)",
          "", "## Signature phrases (reuse naturally, never force)",
          ", ".join('"%s" (%sx)' % (x["phrase"], x["count"]) for x in p["signature_phrases"]) or "(not enough text yet)",
          "", "## Common vocabulary (topic words included)",
          ", ".join(p["favorite_words"][:25])]
    return "\n".join(L)


# ---------------------------------------------------------------------- store

def resolve_home(args):
    if args.home:
        return os.path.abspath(os.path.expanduser(args.home))
    if os.environ.get("IDIOLECT_HOME"):
        return os.path.abspath(os.path.expanduser(os.environ["IDIOLECT_HOME"]))
    bundled = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    if os.path.exists(os.path.join(bundled, "corpus.json")):
        return bundled
    return os.path.join(os.path.expanduser("~"), ".idiolect", "profiles", args.profile)


def load_corpus(home, only=None):
    p = os.path.join(home, "corpus.json")
    if not os.path.exists(p):
        die("no writing samples yet at %s. Add some with: idiolect.py add <files or folders>" % home)
    with open(p, encoding="utf-8") as f:
        corpus = json.load(f)
    if only:
        pats = [x.strip().lower() for x in only.split(",") if x.strip()]
        corpus["docs"] = [d for d in corpus["docs"] if any(x in d["name"].lower() for x in pats)]
        if not corpus["docs"]:
            die("--only matched no samples. Run `status` to see the sample names.")
    return corpus


def cmd_build(args, home):
    src = os.path.join(home, "corpus")
    os.makedirs(src, exist_ok=True)
    docs, skipped = [], []
    for root, _, files in os.walk(src):
        for name in sorted(files):
            path = os.path.join(root, name)
            if name.startswith(".") or os.path.splitext(name)[1].lower() not in TEXT_EXT:
                skipped.append(name)
                continue
            text = extract(path)
            n = len(tokens(text))
            if n < 20:
                skipped.append(name + " (no readable text; scanned PDFs need OCR first)")
                continue
            docs.append({"name": os.path.relpath(path, src), "words": n, "text": text})
    if not docs:
        die("no readable samples in %s. Supported: %s" % (src, ", ".join(sorted(TEXT_EXT))))
    docs.sort(key=lambda d: d["name"])
    corpus = {"idiolect_version": VERSION, "docs": docs,
              "hash": hashlib.sha256("".join(d["text"] for d in docs).encode()).hexdigest()[:16]}
    with open(os.path.join(home, "corpus.json"), "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False)
    profile = build_profile(corpus)
    with open(os.path.join(home, "profile.json"), "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=1)
    total = sum(d["words"] for d in docs)
    print("Built the style profile from %d documents, %d words. Stored in %s" % (len(docs), total, home))
    if skipped:
        print("Skipped: " + "; ".join(skipped))
    if total < 20000:
        print("Tip: %d words works, but accuracy improves a lot up to about 20,000 to 50,000 words." % total)


def cmd_add(args, home):
    dst = os.path.join(home, "corpus")
    os.makedirs(dst, exist_ok=True)
    n = 0
    for p in args.paths:
        p = os.path.expanduser(p)
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for name in files:
                    if os.path.splitext(name)[1].lower() in TEXT_EXT:
                        shutil.copy2(os.path.join(root, name), os.path.join(dst, name))
                        n += 1
        elif os.path.isfile(p):
            shutil.copy2(p, os.path.join(dst, os.path.basename(p)))
            n += 1
        else:
            die("not found: " + p)
    print("Added %d file(s)." % n)
    cmd_build(args, home)


def cmd_status(args, home):
    if not os.path.exists(os.path.join(home, "corpus.json")):
        print("No style profile yet. Home: %s\nAdd writing samples with: idiolect.py add <files or folders>" % home)
        return
    c = load_corpus(home)
    print("Home: %s\n%d documents, %d words" % (home, len(c["docs"]), sum(d["words"] for d in c["docs"])))
    for d in c["docs"]:
        print("  %7d  %s" % (d["words"], d["name"]))
    note = repeats_note(c)
    if note:
        print(note)


def cmd_profile(args, home):
    load_corpus(home)
    with open(os.path.join(home, "profile.json"), encoding="utf-8") as f:
        p = json.load(f)
    print(json.dumps(p, indent=1) if args.json else render_profile(p))


def cmd_exemplars(args, home):
    corpus = load_corpus(home, args.only)
    pieces = []
    for d in corpus["docs"]:
        for c in chunk(sentences(d["text"]), args.words):
            pieces.append((d["name"], c))
    if args.all:
        print("The writer's complete samples. Read all of it for voice. Do not copy sentences from it.\n")
        for d in corpus["docs"]:
            print("--- %s ---\n%s\n" % (d["name"], d["text"]))
        return
    q = {w for w in tokens(args.about or "") if content(w)}
    step = max(1, len(pieces) // args.k)
    spaced = [pieces[(args.seed + i * step) % len(pieces)] for i in range(args.k)]
    if q:
        scored = sorted(pieces, key=lambda p: -sum(w in q for _, ws in p[1] for w in ws))
        hits = [p for p in scored[:args.k] if any(w in q for _, ws in p[1] for w in ws)]
        spaced = (hits + [p for p in spaced if p not in hits])[:args.k]
    print("Real passages by the writer. Use them to hear the voice. Do not copy sentences from them.\n")
    for name, c in spaced:
        print("--- from %s ---\n%s\n" % (name, " ".join(s for s, _ in c)))


# ------------------------------------------------------------ reading record

READ_MIN = 4000      # words of the writer's own text to read before a draft is scored
READ_TTL = 12 * 3600


def state_path(home):
    key = hashlib.sha1(os.path.abspath(home).encode("utf-8")).hexdigest()[:12]
    return os.path.join(tempfile.gettempdir(), "idiolect-read-%s.json" % key)


def read_state(home):
    try:
        with open(state_path(home), encoding="utf-8") as f:
            st = json.load(f)
        if time.time() - st.get("t", 0) < READ_TTL:
            return st
    except (OSError, ValueError):
        pass
    return {"t": time.time(), "pages": {}}


def words_read(st):
    return sum(st["pages"].values())


def required_reading(whole):
    return min(READ_MIN, sum(d["words"] for d in whole["docs"]))


def pages(corpus, size):
    """The selection cut into pages at sentence ends, one sample after another in turn, so early pages span the samples."""
    per = [[(d["name"], c) for c in chunk(sentences(d["text"]), size)] for d in corpus["docs"]]
    return [q[i] for i in range(max(map(len, per))) for q in per if i < len(q)]


def cmd_read(args, home):
    whole = load_corpus(home)
    corpus = load_corpus(home, args.only)
    size = max(150, min(args.words, 1500))
    pp = pages(corpus, size)
    st = read_state(home)
    tag = "%s|%d|" % (args.only or "", size)
    if args.page:
        n = args.page
    else:
        n = next((i for i in range(1, len(pp) + 1) if tag + str(i) not in st["pages"]), len(pp))
    if not 1 <= n <= len(pp):
        die("there are %d pages in this selection." % len(pp))
    name, c = pp[n - 1]
    body = " ".join(s for s, _ in c)
    count = sum(len(ws) for _, ws in c)
    st["pages"][tag + str(n)] = count
    st["t"] = time.time()
    saved = True
    try:
        with open(state_path(home), "w", encoding="utf-8") as f:
            json.dump(st, f)
    except OSError:
        saved = False
    need, have = required_reading(whole), words_read(st)
    print("PAGE %d of %d, from %s. The writer's own text. Read every sentence for how it is built. Do not copy sentences.\n" % (n, len(pp), name))
    print(body)
    print("\nEND OF PAGE %d. If this line is missing from what you see, the output was cut off: run it again with --words %d."
          % (n, max(150, size // 2)))
    if saved and have < need:
        print("Read so far: %d of the %d words needed before a draft can be scored. Next: read%s --page %d" % (
            have, need, " --only " + args.only if args.only else "", n + 1 if n < len(pp) else 1))
    elif saved:
        print("Read so far: %d words. Enough to draft. Further pages are still worth reading." % have)


def skeleton(text):
    """A sentence with its content words blanked: the frame of glue words and punctuation it is built on."""
    out = ["^"]
    for w in SKEL_RE.findall(text.lower()):
        if w in FW_SET or "'" in w or not w[0].isalpha():
            out.append(w)
        elif w.endswith("ing"):
            out.append("-ing")
        elif w.endswith("ed"):
            out.append("-ed")
        elif w.endswith("ly"):
            out.append("-ly")
        elif out[-1] != "_":
            out.append("_")
    return out + ["$"]


SKEL_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?|[,;:()?!\u2014\"]")


def frame(sents):
    c = Counter()
    for t, _ in sents:
        k = skeleton(t)
        c.update(zip(k, k[1:], k[2:]))
    return c


def cosine(a, b):
    dot = sum(v * b[g] for g, v in a.items())
    na, nb = sum(v * v for v in a.values()), sum(v * v for v in b.values())
    return dot / math.sqrt(na * nb) if na and nb else 0.0


def paragraphs(text):
    return [p for p in (sentences(x) for x in re.split(r"\n\s*\n", text)) if p]


def passages(corpus, size):
    """Windows of whole sentences of about `size` words, tagged by where they sit in their sample."""
    out = []
    for d in corpus["docs"]:
        cs = chunk(sentences(d["text"]), size)
        for i, c in enumerate(cs):
            where = "opening" if i == 0 else ("closing" if i == len(cs) - 1 else "middle")
            out.append((d["name"], where, c, frame(c)))
    return out


def nearest(par, pool, where, k, taken=()):
    f = frame(par)
    topic = {w for _, ws in par for w in ws if content(w)}

    def fit(x):
        shared = len(topic & {w for _, ws in x[2] for w in ws}) / max(1, len(topic))
        return cosine(f, x[3]) + shared + (0.05 if x[1] == where else 0.0)
    ranked = sorted(pool, key=lambda x: -fit(x))
    return [x for x in ranked if id(x) not in taken][:k]


def cmd_compare(args, home):
    corpus = load_corpus(home, args.only)
    pars = paragraphs(read_draft(args.draft))
    n = args.para or 1
    if not 1 <= n <= len(pars):
        die("the draft has %d paragraphs." % len(pars))
    par = pars[n - 1]
    size = max(60, min(170, sum(len(ws) for _, ws in par)))
    where = "opening" if n == 1 else ("closing" if n == len(pars) and len(pars) > 1 else "middle")
    print("PARAGRAPH %d of %d of the draft:\n%s\n" % (n, len(pars), " ".join(t for t, _ in par)))
    print("REAL PASSAGES by the writer built most like it (%s of a piece where possible). Go through the draft paragraph "
          "sentence by sentence. For each sentence, find a sentence here or in the pages you read that is built the same way. "
          "Where there is none, the writer would not have built it that way: write it again the way these are built. "
          "Take the construction, never the words.\n" % where)
    for name, w, c, _ in nearest(par, passages(corpus, size), where, args.k):
        print("--- %s (%s) ---\n%s\n" % (name, w, " ".join(t for t, _ in c)))
    if n < len(pars):
        print("Next: compare %s --para %d" % (args.draft, n + 1))


def read_draft(path):
    if path == "-":
        return clean(sys.stdin.read())
    if not os.path.exists(path):
        die("draft not found: " + path)
    return extract(path)


MIN_ONLY_WORDS = 12000


def select(home, only):
    """Corpus to measure against. A selection that is too small gives loose ranges, so it is refused."""
    whole = load_corpus(home)
    if not only:
        return whole, whole, None
    sub = load_corpus(home, only)
    n = sum(d["words"] for d in sub["docs"])
    if n < MIN_ONLY_WORDS and len(sub["docs"]) < len(whole["docs"]):
        return whole, whole, ("--only matched %d words, under the %d needed for reliable ranges, so the draft was "
                              "measured against the whole corpus. Widen the selection or leave --only off." % (n, MIN_ONLY_WORDS))
    return sub, whole, None


def cmd_score(args, home):
    corpus, whole, note = select(home, args.only)
    if not args.check and os.access(tempfile.gettempdir(), os.W_OK):
        need, have = required_reading(whole), words_read(read_state(home))
        if have < need:
            print("NOT SCORED. A draft is scored only after the writer's own text has been read in this session: %d of %d "
                  "words read so far.\nA draft written from the style card alone does not sound like the writer, whatever it "
                  "scores. Run `read` (add --only for samples of the same kind) page by page until it says enough has been "
                  "read, then write the piece again from the start, and score that.\n(To measure a text the user wrote or "
                  "supplied, and not a draft of yours, use --check.)" % (have, need))
            sys.exit(2)
    r = score(corpus, read_draft(args.draft), args.threshold, args.max_copy, full_corpus=whole)
    if note:
        r["notes"].insert(0, note)
    print(json.dumps(r, indent=1) if args.json else render_score(r))
    if not args.json and not args.check:
        pars = paragraphs(read_draft(args.draft))
        if pars:
            print("\nNEXT, whatever the verdict: the numbers do not hear voice. Run `compare %s --para 1` and work through "
                  "every paragraph (%d) against the writer's real passages before delivering." % (args.draft, len(pars)))


def pca2(rows):
    """First two principal components by power iteration. rows: equal-length lists."""
    n, d = len(rows), len(rows[0])
    mu = [sum(r[j] for r in rows) / n for j in range(d)]
    sd = [math.sqrt(sum((r[j] - mu[j]) ** 2 for r in rows) / n) or 1.0 for j in range(d)]
    X = [[(r[j] - mu[j]) / sd[j] for j in range(d)] for r in rows]
    comps = []
    for c in range(2):
        v = [math.sin(j * (c + 1) + 1.0) for j in range(d)]
        for _ in range(60):
            for u in comps:
                dot = sum(a * b for a, b in zip(v, u))
                v = [a - dot * b for a, b in zip(v, u)]
            xv = [sum(a * b for a, b in zip(r, v)) for r in X]
            v = [sum(X[i][j] * xv[i] for i in range(n)) for j in range(d)]
            norm = math.sqrt(sum(a * a for a in v)) or 1.0
            v = [a / norm for a in v]
        comps.append(v)
    return lambda r: [sum((r[j] - mu[j]) / sd[j] * u[j] for j in range(d)) for u in comps]


def cmd_report(args, home):
    corpus, whole, _ = select(home, args.only)
    extra = [("Draft", read_draft(args.draft))]
    for item in args.also or []:
        label, _, path = item.partition("=")
        extra.append((label, read_draft(path)))
    r = score(corpus, extra[0][1], args.threshold, args.max_copy, full_corpus=whole)
    b = Baseline(corpus, r["draft_words"])
    keys = [k for k in ALL_KEYS if b.sd[k] > 0 and (not k.startswith("fw:") or b.mean[k] >= 1.0)]
    proj = pca2([[f[k] for k in keys] for f in b.feats])
    own = [proj([f[k] for k in keys]) for f in b.feats]
    pts = [(label, proj([features(sentences(t))[k] for k in keys])) for label, t in extra]
    xs = [p[0] for p in own] + [p[1][0] for p in pts]
    ys = [p[1] for p in own] + [p[1][1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    W, H, M = 640, 420, 30
    sx = lambda x: M + (x - x0) / ((x1 - x0) or 1) * (W - 2 * M)
    sy = lambda y: H - M - (y - y0) / ((y1 - y0) or 1) * (H - 2 * M)
    colors = ["#d9480f", "#1971c2", "#2f9e44", "#9c36b5", "#e8590c"]
    svg = ['<svg viewBox="0 0 %d %d" role="img" aria-label="Style map">' % (W, H)]
    svg += ['<circle cx="%.1f" cy="%.1f" r="4" fill="#868e96" fill-opacity=".45"/>' % (sx(x), sy(y)) for x, y in own]
    for i, (label, (x, y)) in enumerate(pts):
        col = colors[i % len(colors)]
        svg.append('<circle cx="%.1f" cy="%.1f" r="8" fill="%s" stroke="#fff" stroke-width="2"/>'
                   '<text x="%.1f" y="%.1f" fill="%s" font-size="13" font-weight="600" text-anchor="%s">%s</text>' % (
                       sx(x), sy(y), col, sx(x) + (12 if sx(x) < W * 0.6 else -12), sy(y) + 4, col,
                       "start" if sx(x) < W * 0.6 else "end", html.escape(label)))
    svg.append("</svg>")
    rows = "".join("<tr><td>%s</td><td>%.3f</td><td>%.3f</td><td>%.3f</td><td>%s</td></tr>" % (
        m["label"], m["value"], m["writer_median"], m["writer_limit"], m["status"]) for m in r["metrics"].values())
    page = """<!doctype html><meta charset="utf-8"><title>Idiolect style report</title>
<style>body{font:15px/1.5 system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 16px;color:#212529;background:#fff}
svg{width:100%%;border:1px solid #dee2e6;border-radius:8px;background:#f8f9fa}table{border-collapse:collapse;width:100%%}
td,th{text-align:left;padding:6px 8px;border-bottom:1px solid #dee2e6}pre{white-space:pre-wrap;background:#f8f9fa;padding:12px;border-radius:8px}</style>
<h1>Style report: %s</h1>
<p>Each grey dot is one piece of the writer's own writing (about %d words). Pieces that are written alike sit close together.
Coloured dots are the texts being checked. A draft that lands inside the grey cloud is statistically at home in this writer's work.
The map is a principal component analysis: it squeezes %d style measurements into the two directions where the writer varies most.</p>
%s
<h2>Distances</h2><table><tr><th>Measure</th><th>Draft</th><th>Writer median</th><th>Limit</th><th>Result</th></tr>%s</table>
<h2>Details</h2><pre>%s</pre>""" % (r["verdict"], b.target, len(keys), "".join(svg), rows, html.escape(render_score(r)))
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(page)
    print("Wrote " + args.out)


def cmd_pack(args, home):
    load_corpus(home)
    skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    name = re.sub(r"[^a-z0-9-]+", "-", args.name.lower()).strip("-")
    out = os.path.join(os.path.abspath(args.out), name)
    if os.path.exists(out):
        die("%s already exists. Remove it or choose another --out." % out)
    shutil.copytree(skill, out, ignore=shutil.ignore_patterns("data", "__pycache__", "*.pyc"))
    os.makedirs(os.path.join(out, "data"))
    for f in ("corpus.json", "profile.json"):
        shutil.copy2(os.path.join(home, f), os.path.join(out, "data", f))
    md = os.path.join(out, "SKILL.md")
    with open(md, encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"^name: .*$", "name: " + name, text, count=1, flags=re.M)
    if args.writer:
        text = re.sub(r"^description: ", "description: Personal style profile for %s. " % args.writer, text, count=1, flags=re.M)
    with open(md, "w", encoding="utf-8") as f:
        f.write(text)
    zpath = shutil.make_archive(out, "zip", os.path.dirname(out), name)
    # the same skill wrapped as a plugin (plugin.json at the root, skill under skills/)
    pdir = out + "-plugin"
    if os.path.exists(pdir):
        shutil.rmtree(pdir)
    shutil.copytree(out, os.path.join(pdir, "skills", name))
    manifest = {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", "name": name,
                "version": VERSION,
                "description": "Personal style profile%s: write in this person's own style, checked statistically "
                               "against their writing." % (" for " + args.writer if args.writer else "")}
    with open(os.path.join(pdir, "plugin.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    os.makedirs(os.path.join(pdir, ".claude-plugin"))
    with open(os.path.join(pdir, ".claude-plugin", "plugin.json"), "w", encoding="utf-8") as f:
        json.dump({k: manifest[k] for k in ("name", "version", "description")}, f, indent=2)
    ppath = shutil.make_archive(pdir, "zip", pdir)
    shutil.rmtree(pdir)
    print("Skill zip (upload as a skill in Claude or ChatGPT): %s\nPlugin zip (upload as a plugin where plugin upload "
          "is offered): %s\nBoth contain the writing samples. Keep them private." % (zpath, ppath))


ONLY_HELP = ("comma-separated parts of sample names; use only the matching samples "
             "(for a corpus that mixes kinds of writing, e.g. --only essay,paper)")


def main():
    ap = argparse.ArgumentParser(prog="idiolect", description=__doc__.split("\n")[0])
    ap.add_argument("--home", help="folder holding corpus/, corpus.json and profile.json")
    ap.add_argument("--profile", default="default", help="named profile under ~/.idiolect (e.g. essays, emails)")
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="add writing samples (files or folders) and rebuild")
    s.add_argument("paths", nargs="+")
    sub.add_parser("build", help="rebuild the profile from <home>/corpus")
    sub.add_parser("status", help="list the samples in the corpus")
    s = sub.add_parser("profile", help="print the style card")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("exemplars", help="print real passages to prime the voice")
    s.add_argument("--about", help="topic words, to prefer passages on a similar subject")
    s.add_argument("--only", metavar="NAMES", help=ONLY_HELP)
    s.add_argument("--all", action="store_true", help="print the whole corpus (sensible up to about 30,000 words)")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--words", type=int, default=260)
    s.add_argument("--seed", type=int, default=0)
    for name, hlp in (("score", "score a draft against the writer"), ("report", "write an HTML report with a style map")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("draft", help="file path, or - for stdin")
        s.add_argument("--only", metavar="NAMES", help=ONLY_HELP)
        s.add_argument("--threshold", type=float, default=75.0, help="percentile of the writer's own pieces that counts as in range")
        s.add_argument("--max-copy", type=int, default=6, help="longest word run that may match the samples verbatim")
        if name == "score":
            s.add_argument("--json", action="store_true")
            s.add_argument("--check", action="store_true",
                           help="the text is one the user wrote or supplied, not a draft written with this skill")
        else:
            s.add_argument("--out", default="idiolect-report.html")
            s.add_argument("--also", action="append", metavar="LABEL=PATH", help="plot another text for comparison")
    s = sub.add_parser("read", help="print the writer's own text one page at a time (required before drafting)")
    s.add_argument("--only", metavar="NAMES", help=ONLY_HELP)
    s.add_argument("--page", type=int, help="page number; default is the next unread page")
    s.add_argument("--words", type=int, default=500, help="words per page (default 500)")
    s = sub.add_parser("compare", help="set one paragraph of a draft beside real passages built like it")
    s.add_argument("draft")
    s.add_argument("--para", type=int, help="paragraph number (default 1)")
    s.add_argument("--only", metavar="NAMES", help=ONLY_HELP)
    s.add_argument("-k", type=int, default=3)
    s = sub.add_parser("pack", help="bundle engine + this corpus into a personal skill")
    s.add_argument("--name", required=True)
    s.add_argument("--writer", help="the writer's name, added to the skill description")
    s.add_argument("--out", default=".")
    args = ap.parse_args()
    home = resolve_home(args)
    {"add": cmd_add, "build": cmd_build, "status": cmd_status, "profile": cmd_profile,
     "exemplars": cmd_exemplars, "read": cmd_read, "compare": cmd_compare, "score": cmd_score, "report": cmd_report, "pack": cmd_pack}[args.cmd](args, home)


if __name__ == "__main__":
    main()
