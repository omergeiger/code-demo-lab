"""
CL01 — Text Preprocessing Fundamentals
spaCy (modern pipeline) vs NLTK (classic toolkit) on the same input text.

Covers: tokenization, lemmatization vs stemming, stopword removal,
        named entity recognition, WordNet lexical lookups.
"""

import spacy
import nltk
from nltk.stem import PorterStemmer
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords, wordnet
from nltk import pos_tag, ne_chunk

# One-time resource downloads — silent after first run
for _resource in [
    "punkt", "punkt_tab", "stopwords", "wordnet",
    "averaged_perceptron_tagger", "averaged_perceptron_tagger_eng",
    "maxent_ne_chunker", "maxent_ne_chunker_tab", "words",
]:
    nltk.download(_resource, quiet=True)


TEXT = (
    "Apple Inc. announced yesterday that it will acquire British AI startup "
    "DeepMind for an undisclosed sum. CEO Tim Cook confirmed the deal in a "
    "press conference held in San Francisco, calling it a transformative "
    "investment in artificial intelligence research. The acquisition is "
    "expected to close by early 2025, pending regulatory approval."
)

COMPARE_WORDS = [
    "announced", "acquisition", "regulatory", "transformative",
    "running", "better", "studies",
]


def header(title: str) -> None:
    print(f"\n{'─' * 62}")
    print(f"  {title}")
    print(f"{'─' * 62}")


def main() -> None:
    print("CL01 — Text Preprocessing Fundamentals")
    print("spaCy vs NLTK on the same input text\n")
    print(f"Input:\n  {TEXT}\n")

    nlp = spacy.load("en_core_web_sm")
    doc = nlp(TEXT)
    stemmer = PorterStemmer()
    nltk_stops = set(stopwords.words("english"))
    nk_tok = word_tokenize(TEXT)

    # ── 1. TOKENIZATION ──────────────────────────────────────────────────────
    header("1. Tokenization")
    sp_tok = [t.text for t in doc if not t.is_space]
    print(f"  spaCy ({len(sp_tok):3d} tokens): {sp_tok[:12]} …")
    print(f"  NLTK  ({len(nk_tok):3d} tokens): {nk_tok[:12]} …")
    print()
    print("  spaCy: punctuation is a separate token; whitespace is ignored.")
    print("  NLTK word_tokenize: splits contractions (e.g. it's → it, 's).")

    # ── 2. LEMMATIZATION vs STEMMING ─────────────────────────────────────────
    header("2. Lemmatization (spaCy) vs Stemming (NLTK Porter)")
    print(f"  {'Word':<22} {'spaCy lemma':<22} {'NLTK stem'}")
    print(f"  {'─' * 20}  {'─' * 20}  {'─' * 20}")
    for word in COMPARE_WORDS:
        lemma = nlp(word)[0].lemma_
        stem = stemmer.stem(word)
        print(f"  {word:<22} {lemma:<22} {stem}")
    print()
    print("  Lemmatization: morphological analysis → valid dictionary words.")
    print("  Stemming: heuristic suffix stripping → may produce non-words.")

    # ── 3. STOPWORD REMOVAL ───────────────────────────────────────────────────
    header("3. Stopword Removal")
    sp_content = [
        t.text for t in doc if not t.is_stop and not t.is_punct and not t.is_space
    ]
    nk_content = [t for t in nk_tok if t.lower() not in nltk_stops and t.isalpha()]
    print(f"  spaCy content words ({len(sp_content)}): {sp_content}")
    print(f"  NLTK  content words ({len(nk_content)}): {nk_content}")

    sp_lower = {t.lower() for t in sp_content}
    nk_lower = {t.lower() for t in nk_content}
    sp_only = sorted(sp_lower - nk_lower)
    nk_only = sorted(nk_lower - sp_lower)
    if sp_only:
        print(f"\n  spaCy keeps, NLTK drops : {sp_only}")
    if nk_only:
        print(f"  NLTK keeps, spaCy drops : {nk_only}")

    # ── 4. NAMED ENTITY RECOGNITION ──────────────────────────────────────────
    header("4. Named Entity Recognition")
    print("  spaCy — neural model (en_core_web_sm):")
    for ent in doc.ents:
        print(f"    {ent.text:<38} {ent.label_:<10} {spacy.explain(ent.label_)}")

    print()
    print("  NLTK — rule-based binary chunker (maxent):")
    tagged = pos_tag(nk_tok)
    tree = ne_chunk(tagged, binary=False)
    found = False
    for subtree in tree:
        if hasattr(subtree, "label"):
            entity = " ".join(w for w, _ in subtree.leaves())
            print(f"    {entity:<38} {subtree.label()}")
            found = True
    if not found:
        print("    (none detected — classical chunker often misses proper nouns)")
    print()
    print("  spaCy's neural NER generalizes far better than NLTK's rule-based")
    print("  chunker, which relies on a small set of handcrafted POS patterns.")

    # ── 5. WORDNET LEXICAL RESOURCE ───────────────────────────────────────────
    header("5. WordNet Lexical Resource (NLTK only)")
    print("  WordNet is a hand-curated semantic network — no equivalent in spaCy.\n")
    for word in ["acquisition", "transform", "intelligence"]:
        synsets = wordnet.synsets(word)
        if not synsets:
            continue
        syn = synsets[0]
        synonyms = [l.name().replace("_", " ") for l in syn.lemmas()][:5]
        hypernyms = [h.name().split(".")[0].replace("_", " ") for h in syn.hypernyms()]
        antonyms = [a.name() for l in syn.lemmas() for a in l.antonyms()][:3]
        print(f"  '{word}'")
        print(f"    definition : {syn.definition()}")
        print(f"    synonyms   : {', '.join(synonyms)}")
        print(f"    hypernyms  : {', '.join(hypernyms) or '—'}")
        if antonyms:
            print(f"    antonyms   : {', '.join(antonyms)}")
        print()

    # ── SUMMARY ───────────────────────────────────────────────────────────────
    header("Summary: When to Use Which")
    print("""
  spaCy                          NLTK
  ─────────────────────────────  ─────────────────────────────────────
  Production NLP pipelines       Research / teaching / prototyping
  Fast, opinionated, batteries   Modular, mix-and-match components
  Neural NER, dep. parsing       Rule-based NE chunker, POS tagger
  Lemmatization                  Stemming (Porter, Snowball, Lancaster)
  No lexical databases           WordNet — synonyms, hypernyms, senses
  Active development             Stable / mature, smaller updates
    """)


if __name__ == "__main__":
    main()
