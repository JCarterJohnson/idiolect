"""Run with: python -m unittest discover tests"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "idiolect", "scripts"))
import idiolect as I


def writer(seed, n, style):
    """Synthetic writer: `style` sets sentence length and favourite glue words."""
    r = random.Random(seed)
    nouns = "river road engine garden letter window market harbor field kitchen winter station".split()
    verbs = "carried watched followed remembered opened crossed counted painted mended borrowed".split()
    out = []
    for _ in range(n):
        s = []
        for _ in range(r.randint(*style["clauses"])):
            s.append("%s %s %s %s the %s" % (r.choice(style["glue"]), r.choice(["we", "they", "i"]),
                                             r.choice(verbs), r.choice(style["glue"]), r.choice(nouns)))
        out.append((style["join"].join(s)).capitalize() + ".")
    return " ".join(out)


A = {"clauses": (1, 2), "glue": ["but", "so", "then", "just", "still"], "join": ", "}
B = {"clauses": (3, 5), "glue": ["however", "whereas", "although", "therefore", "upon"], "join": "; "}


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = {"docs": [{"name": "a%d" % i, "text": writer(i, 400, A)} for i in range(3)]}

    def test_sentences(self):
        s = I.sentences('Dr. Smith arrived. "Is it late?" he asked. It was.')
        self.assertEqual(len(s), 3)

    def test_features_complete(self):
        f = I.features(I.sentences(writer(1, 30, A)))
        self.assertEqual(set(f), set(I.ALL_KEYS))

    def test_own_text_passes(self):
        r = I.score(self.corpus, writer(99, 40, A), threshold=99, max_copy=50)
        self.assertTrue(all(m["status"] == "in range" for m in r["metrics"].values()), r["metrics"])

    def test_other_writer_fails_with_fixes(self):
        r = I.score(self.corpus, writer(99, 12, B))
        self.assertEqual(r["verdict"], "REVISE")
        self.assertTrue(any("however" in x["feature"] or "semicolons" in x["feature"] for x in r["fixes"]))

    def test_copying_is_caught(self):
        own = self.corpus["docs"][0]["text"][:600]
        r = I.score(self.corpus, own + " " + writer(98, 30, A))
        self.assertTrue(r["copied_runs"])
        self.assertEqual(r["verdict"], "REVISE")

    def test_reworded_sample_is_caught(self):
        rnd = random.Random(5)
        vocab = ["".join(rnd.choice("bcdfglmnprst") + rnd.choice("aeiou") for _ in range(3)) for _ in range(400)]
        docs = [{"name": "d%d" % i, "text": " ".join(rnd.choice(vocab) for _ in range(900)), "words": 900} for i in range(6)]
        corpus = {"docs": docs}
        words = docs[0]["text"].split()[:400]
        reworded = ["moreover" if i % 5 == 4 else w for i, w in enumerate(words)]
        fresh = [rnd.choice(vocab) for _ in range(400)]
        self.assertTrue(I.lean(corpus, None, reworded)["flag"])
        self.assertFalse(I.lean(corpus, None, fresh)["flag"])

    def test_repeated_text_is_reported(self):
        c = dict(self.corpus)
        c["docs"] = self.corpus["docs"] + [dict(self.corpus["docs"][0], name="again.txt")]
        self.assertTrue(I.repeats(c))

    def test_reading_pages_cover_the_samples(self):
        pp = I.pages(self.corpus, 200)
        self.assertEqual(sum(len(ws) for _, c in pp for _, ws in c),
                         sum(len(I.tokens(d["text"])) for d in self.corpus["docs"]))
        self.assertNotEqual(pp[0][0], pp[1][0])

    def test_compare_finds_real_passages(self):
        par = I.sentences(writer(7, 6, A))
        got = I.nearest(par, I.passages(self.corpus, 80), "opening", 3)
        self.assertEqual(len(got), 3)

    def test_profile_builds(self):
        p = I.build_profile(self.corpus)
        self.assertIn("sent_len_mean", p["style"])
        self.assertTrue(I.render_profile(p).startswith("# Style card"))


if __name__ == "__main__":
    unittest.main()
