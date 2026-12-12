# NLP Common Libraries — Demo Plan

This subfolder contains short, focused demos of the core Python libraries used in classical and modern NLP text processing. Each demo combines libraries the way they actually appear together in practice — not one library in isolation, but the natural pairings and pipelines practitioners build.

---

## Library Coverage

| Library | Role | Appears In |
|---------|------|------------|
| **spaCy** | Industrial-strength NLP pipeline — tokenization, POS, lemmatization, NER, dependency parsing, rule-based matching | CL01, CL02, CL04 |
| **NLTK** | Classic NLP toolkit — stemming, stopwords, WordNet, FreqDist, n-grams, collocations | CL01, CL05 |
| **Gensim** | Unsupervised text models — Word2Vec, FastText, LDA, corpus utilities | CL03 |
| **scikit-learn** | ML text features — CountVectorizer, TF-IDF, Naive Bayes | CL02 |
| **regex (stdlib `re`)** | Pattern-based extraction — anchors, groups, lookaheads, named captures | CL04 |
| **matplotlib / wordcloud** | Frequency and corpus visualization | CL05 |

---

## Planned Demos

| # | Name | Libraries | What it shows | Status |
|---|------|-----------|---------------|--------|
| CL01 | [Text Preprocessing Fundamentals](#cl01-text-preprocessing-fundamentals) | spaCy + NLTK | The two foundational NLP stacks side by side: modern pipeline vs. classic toolkit | ✅ Done |
| CL02 | [Classical Text Classification](#cl02-classical-text-classification) | spaCy + scikit-learn | spaCy preprocessing feeding scikit-learn TF-IDF + Naive Bayes — the pre-transformer ML pipeline | ✅ Done |
| CL03 | [Word Embeddings & Semantic Similarity](#cl03-word-embeddings--semantic-similarity) | Gensim + spaCy | Train domain Word2Vec with Gensim; compare against spaCy's pretrained static vectors | Planned |
| CL04 | [Information Extraction Pipeline](#cl04-information-extraction-pipeline) | spaCy + regex | Combine linguistic rules (spaCy Matcher) with pattern rules (regex) to extract structured data | Planned |
| CL05 | [Corpus Analysis & Visualization](#cl05-corpus-analysis--visualization) | NLTK + matplotlib | Frequency distributions, n-grams, collocations, and word cloud from a raw text corpus | Planned |

---

## Demo Specs

### CL01: Text Preprocessing Fundamentals

**Libraries:** spaCy, NLTK  
**Status:** Done - `cl01_preprocessing.py`

**What it shows:**  
Side-by-side comparison of the two most commonly installed NLP libraries on the same input text. Practitioners constantly choose between them — this demo makes that choice concrete.

| Task | spaCy approach | NLTK approach |
|------|---------------|---------------|
| Tokenization | `nlp(text)` pipeline | `word_tokenize()` |
| Normalization | Lemmatization (context-aware, returns real words) | Porter/Snowball stemming (rule-based, may mangle words) |
| Stopwords | `token.is_stop` attribute | `stopwords.words("english")` set lookup |
| Named entities | `doc.ents` (neural NER) | Chunking with POS rules (classical, no neural model) |
| Lexical resources | spaCy's vocab | WordNet synonym/hypernym lookup |

**Script:** `cl01_preprocessing.py`  
**Input:** A short paragraph of news text (hardcoded)  
**Output:** Side-by-side terminal comparison of tokens, lemmas/stems, entities

---

### CL02: Classical Text Classification

**Libraries:** spaCy + scikit-learn  
**Status:** Done - `cl02_classification.py`

**What it shows:**  
The pre-transformer NLP classification pipeline that still runs in production everywhere. spaCy handles linguistic preprocessing (lemmatization, stopword removal); scikit-learn handles feature extraction and classification. Demonstrates the clean separation between text cleaning and learning.

**Pipeline:**
```
raw text
  → spaCy: tokenize → lemmatize → drop stopwords/punctuation
    → scikit-learn CountVectorizer / TF-IDF
      → Multinomial Naive Bayes
        → class prediction + confidence
```

**Dataset:** 20 Newsgroups (fetched by scikit-learn on first run, ~14 MB, then cached)  
**Script:** `cl02_classification.py`  
**Output:** Classification report (precision/recall/F1) comparing raw-text baseline vs. spaCy-lemmatized input, with most discriminative terms per class

---

### CL03: Word Embeddings & Semantic Similarity

**Libraries:** Gensim + spaCy  
**Status:** Planned

**What it shows:**  
Two ways to get dense word vectors — training your own with Gensim Word2Vec on a domain corpus, vs. loading spaCy's pretrained GloVe vectors (from `en_core_web_md`). Directly comparable: same query words, two similarity scores. Shows when to train your own embeddings (domain shift) vs. use pretrained (general vocabulary).

**Tasks demonstrated:**
- Train Word2Vec on a small corpus (e.g., a Project Gutenberg text)
- Find top-N nearest neighbors for query words
- Run the classic king − man + woman analogy
- Load spaCy's static vectors for the same words
- Compare cosine similarities side by side

**Script:** `cl03_embeddings.py`  
**Output:** Nearest-neighbor tables and similarity scores from both models, analogy results

---

### CL04: Information Extraction Pipeline

**Libraries:** spaCy + `re` (stdlib regex)  
**Status:** Planned

**What it shows:**  
The combination every extraction engineer uses: regex for format-based patterns (phone numbers, emails, dates, product codes), spaCy for linguistically-aware patterns (verb phrases, named entities, noun chunks). The demo shows exactly when each tool is the right one and how to merge their results into a unified extraction pass.

**Extraction targets on a sample document:**
- Phone numbers and emails (regex)
- Person and organization names (spaCy NER)
- Custom product SKUs (spaCy EntityRuler with a pattern list)
- "VERB + NOUN" action phrases (spaCy Matcher on POS tags)
- Dates in multiple formats — ISO, "March 5", "next Tuesday" (both tools, compared)

**Script:** `cl04_extraction.py`  
**Output:** Structured dict of extracted fields printed as a table; displacy visualization of entity spans

---

### CL05: Corpus Analysis & Visualization

**Libraries:** NLTK + matplotlib (+ optional wordcloud)  
**Status:** Planned

**What it shows:**  
Classic corpus linguistics tools on a real text corpus. NLTK's analytical layer (FreqDist, BigramCollocationFinder, concordance) pairs naturally with matplotlib for visualization. Good entry point for anyone doing exploratory text analysis before modeling.

**Tasks demonstrated:**
- Load a Project Gutenberg corpus via NLTK's corpus reader
- Clean and filter: lowercase, remove stopwords and punctuation
- Frequency distribution: top-N words, cumulative coverage plot
- Bigram and trigram collocations (PMI-ranked)
- Concordance view: show every sentence a word appears in
- Word cloud (if `wordcloud` is installed; skipped gracefully if not)

**Script:** `cl05_corpus_analysis.py`  
**Output:** Matplotlib frequency plots, collocation table, concordance lines, optional word cloud PNG

---

## Setup

One virtual environment and one `requirements.txt` cover the demos in this folder (CL01 and CL02 are built; CL03-CL05 are planned).

```bash
cd demos/nlp/common_libraries
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

spaCy models need a one-time download after pip install:
```bash
python -m spacy download en_core_web_sm   # CL01, CL02
```

## Running

Each demo is a standalone script — run whichever you want independently:

```bash
python cl01_preprocessing.py
python cl02_classification.py
```

CL03-CL05 (embeddings, extraction, corpus analysis) are planned; see the table above.

---

## Design Principles

- **Meaningful pairings only.** Libraries are combined because they're actually used together, not to pad the demo count.
- **Classical first.** These demos deliberately avoid transformers. They show the toolkit that predates BERT and still powers most production text processing pipelines.
- **Observable outputs.** Every demo prints something readable to the terminal and/or writes a plot file. No black boxes.
- **One shared environment.** One `.venv` and one `requirements.txt` covers all five demos — no per-script setup overhead.
