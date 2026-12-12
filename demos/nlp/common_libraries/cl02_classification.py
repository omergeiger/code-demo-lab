"""
CL02 — Classical Text Classification
spaCy preprocessing feeding scikit-learn TF-IDF + Naive Bayes on 20 Newsgroups.

The pre-transformer NLP classification pipeline. Shows how lemmatization changes
the feature space, and which terms each model finds most class-distinctive.
"""

import time
import numpy as np
import spacy
from sklearn.datasets import fetch_20newsgroups
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, accuracy_score

CATEGORIES = [
    "sci.space",
    "sci.med",
    "rec.sport.hockey",
    "comp.graphics",
    "talk.politics.guns",
    "soc.religion.christian",
]

TOP_N = 7


def header(title: str) -> None:
    print(f"\n{'─' * 62}")
    print(f"  {title}")
    print(f"{'─' * 62}")


def spacy_preprocess(texts: list[str], nlp) -> list[str]:
    """Lemmatize; drop stopwords, punctuation, and single-char tokens."""
    out = []
    for doc in nlp.pipe(texts, batch_size=64, disable=["ner", "parser"]):
        tokens = [
            t.lemma_.lower()
            for t in doc
            if not t.is_stop and not t.is_punct and not t.is_space and len(t.text) > 1
        ]
        out.append(" ".join(tokens))
    return out


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            max_features=20_000,
            min_df=2,
            ngram_range=(1, 2),
            sublinear_tf=True,   # log(1+tf) dampens very high term counts
        )),
        ("clf", MultinomialNB(alpha=0.1)),  # 0.1 smoothing beats default 1.0 on sparse text
    ])


def evaluate(name: str, train_texts, test_texts, train_labels, test_labels) -> tuple:
    t0 = time.time()
    pipe = build_pipeline()
    pipe.fit(train_texts, train_labels)
    preds = pipe.predict(test_texts)
    elapsed = time.time() - t0

    acc = accuracy_score(test_labels, preds)
    short_names = [c.split(".")[-1] for c in CATEGORIES]
    report = classification_report(test_labels, preds, target_names=short_names, digits=3)

    print(f"\n  [{name}]  accuracy: {acc:.3f}  ({elapsed:.1f}s)")
    print()
    print(report)
    return pipe, acc


def show_top_terms(pipe: Pipeline, target_names: list[str]) -> None:
    """Most class-distinctive terms: log P(term|class) minus cross-class mean."""
    feature_names = pipe.named_steps["tfidf"].get_feature_names_out()
    clf = pipe.named_steps["clf"]
    log_probs = clf.feature_log_prob_   # (n_classes, n_features)
    mean_log_prob = log_probs.mean(axis=0)

    print(f"\n  {'Category':<28} {'Top ' + str(TOP_N) + ' distinctive terms'}")
    print(f"  {'─' * 28}  {'─' * 50}")
    # clf.classes_ gives class labels in the order matching log_probs rows;
    # sklearn sorts them alphabetically, not in CATEGORIES list order
    for row_idx, class_label in enumerate(clf.classes_):
        cat_name = target_names[class_label]
        scores = log_probs[row_idx] - mean_log_prob
        top_idx = np.argsort(scores)[-TOP_N:][::-1]
        terms = ", ".join(feature_names[top_idx])
        print(f"  {cat_name:<28} {terms}")


def main() -> None:
    print("CL02 — Classical Text Classification")
    print("spaCy + scikit-learn TF-IDF + Naive Bayes on 20 Newsgroups\n")

    # ── Load data ──────────────────────────────────────────────────────────────
    header("Dataset: 20 Newsgroups (6 categories)")
    print("  Fetching train/test splits …")
    common = dict(
        categories=CATEGORIES,
        remove=("headers", "footers", "quotes"),  # prevent metadata leakage
        random_state=42,
    )
    train = fetch_20newsgroups(subset="train", **common)
    test  = fetch_20newsgroups(subset="test",  **common)
    print(f"  Train: {len(train.data):,} docs    Test: {len(test.data):,} docs")
    print(f"  Categories: {', '.join(CATEGORIES)}")
    print()
    print("  headers/footers/quotes removed — model must learn from body text,")
    print("  not from author signatures or newsgroup names in the metadata.")

    # ── Baseline: raw text ─────────────────────────────────────────────────────
    header("Run 1 — Baseline: raw text → TF-IDF → Naive Bayes")
    _, acc_raw = evaluate(
        "raw text",
        train.data, test.data,
        train.target, test.target,
    )

    # ── spaCy preprocessing ────────────────────────────────────────────────────
    header("Run 2 — spaCy: lemmatize + drop stopwords → TF-IDF → Naive Bayes")
    print("  Loading en_core_web_sm …")
    nlp = spacy.load("en_core_web_sm")

    print(f"  Preprocessing {len(train.data):,} training docs …")
    t0 = time.time()
    train_clean = spacy_preprocess(train.data, nlp)
    print(f"  done ({time.time() - t0:.1f}s)")

    print(f"  Preprocessing {len(test.data):,} test docs …")
    t0 = time.time()
    test_clean = spacy_preprocess(test.data, nlp)
    print(f"  done ({time.time() - t0:.1f}s)")

    pipe_spacy, acc_spacy = evaluate(
        "spaCy-lemmatized",
        train_clean, test_clean,
        train.target, test.target,
    )

    # ── Comparison ─────────────────────────────────────────────────────────────
    header("Accuracy Comparison")
    delta = acc_spacy - acc_raw
    sign = "+" if delta >= 0 else ""
    print(f"  Raw text baseline : {acc_raw:.3f}")
    print(f"  spaCy preprocessed: {acc_spacy:.3f}  ({sign}{delta:.3f})")
    print()
    if abs(delta) < 0.005:
        print("  Nearly identical — TF-IDF's own normalization (min_df, sublinear_tf)")
        print("  already handles much of what lemmatization would add. The vocabulary")
        print("  reduction from lemmatization rarely hurts, but doesn't always help.")
    elif delta > 0:
        print("  Lemmatization wins — collapsing inflections (run/runs/running → run)")
        print("  reduces feature fragmentation and concentrates signal in fewer terms.")
    else:
        print("  Raw text wins — TF-IDF bigrams capture enough signal, and")
        print("  lemmatization can sometimes merge discriminative surface forms.")

    # ── Distinctive terms ──────────────────────────────────────────────────────
    header("Most Distinctive Terms per Category (spaCy model)")
    show_top_terms(pipe_spacy, train.target_names)
    print()
    print("  Ranked by: log P(term|class) - mean log P(term) across all classes.")
    print("  This surfaces terms that are specifically predictive of one class,")
    print("  not just frequent overall (e.g. 'say', 'know' appear everywhere).")

    # ── Vocabulary effect ──────────────────────────────────────────────────────
    header("Vocabulary Size: Raw vs spaCy-preprocessed (uncapped)")
    # Remove max_features cap to see the true vocabulary difference
    uncapped = TfidfVectorizer(min_df=2, ngram_range=(1, 2), sublinear_tf=True)
    n_raw   = len(uncapped.fit(train.data).vocabulary_)
    n_spacy = len(uncapped.fit(train_clean).vocabulary_)
    reduction = (n_raw - n_spacy) / n_raw * 100
    print(f"  Raw text : {n_raw:,} unique features")
    print(f"  spaCy    : {n_spacy:,} unique features  ({reduction:.0f}% smaller)")
    print()
    print("  Lemmatization merges inflected forms (ran/run/running → run) and")
    print("  removing stopwords eliminates high-frequency noise terms. The")
    print("  smaller vocabulary means each surviving feature is more informative.")

    # ── Pipeline anatomy ───────────────────────────────────────────────────────
    header("Pipeline Anatomy")
    print("""
  raw text
    ─── spaCy (optional) ───────────────────────────────────────────
    │  tokenize → lemmatize → drop stopwords, punct, 1-char tokens
    ────────────────────────────────────────────────────────────────
    → TfidfVectorizer
        max_features=20,000   cap vocabulary; keeps most informative terms
        ngram_range=(1,2)     unigrams + bigrams ("space shuttle", "ice hockey")
        sublinear_tf=True     log(1+tf) — dampens very frequent terms
        min_df=2              drop hapax legomena (appear in only 1 doc)
    → MultinomialNB(alpha=0.1)
        models P(class|features) via Bayes rule
        alpha=0.1 smoothing: less aggressive than default 1.0 on sparse text
    → predicted class

  Why Naive Bayes for text?
    Assumes feature independence given the class — wrong in theory, but
    the strong regularization from this assumption generalizes well on
    high-dimensional, sparse bag-of-words vectors. Fast to train, easy
    to interpret via feature_log_prob_. Still a solid baseline in 2025.
    """)


if __name__ == "__main__":
    main()
