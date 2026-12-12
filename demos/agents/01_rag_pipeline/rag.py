#!/usr/bin/env python3
"""
RAG (Retrieval-Augmented Generation) pipeline demo.

Corpus  : ~20 Wikipedia articles on the history of AI/ML
Embedder: nomic-embed-text via Ollama
Store   : ChromaDB (local, persistent at .chroma/)
LLM     : llama3.2 via Ollama
"""

import argparse
import re
import time

import chromadb
import ollama
import wikipedia

wikipedia.set_user_agent("rag-demo/1.0 (https://github.com/omergeiger/code-demo-lab; educational)")

EMBED_MODEL = "nomic-embed-text"
LLM_MODEL = "llama3.2"
COLLECTION = "ai_history"
CHROMA_PATH = ".chroma"
CHUNK_WORDS = 400
OVERLAP_WORDS = 40
TOP_K = 5

ARTICLES = [
    "History of artificial intelligence",
    "Turing test",
    "Dartmouth workshop",
    "Perceptron",
    "Artificial intelligence winter",
    "Expert system",
    "Backpropagation",
    "Support vector machine",
    "Deep learning",
    "Convolutional neural network",
    "Long short-term memory",
    "Word2vec",
    "Generative adversarial network",
    "Transformer (machine learning model)",
    "AlphaGo",
    "BERT (language model)",
    "GPT (language model)",
    "ImageNet",
    "Geoffrey Hinton",
    "Yann LeCun",
]

EXAMPLE_QUESTIONS = [
    "What caused the first AI winter and when did it occur?",
    "Who invented backpropagation and what problem does it solve?",
    "How did AlexNet change the trajectory of deep learning?",
    "What is the difference between an LSTM and a vanilla RNN?",
    "What was the Dartmouth workshop and why is it significant?",
    "How does the Transformer architecture differ from RNNs?",
    "What role did ImageNet play in the deep learning renaissance?",
]


# ── Corpus ────────────────────────────────────────────────────────────────────

def chunk_text(text: str) -> list[str]:
    words = text.split()
    step = CHUNK_WORDS - OVERLAP_WORDS
    return [
        " ".join(words[i : i + CHUNK_WORDS])
        for i in range(0, max(1, len(words) - OVERLAP_WORDS), step)
    ]


def safe_id(title: str, idx: int) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", title) + f"__{idx}"


def fetch_and_index(col: chromadb.Collection, verbose: bool = False) -> None:
    if verbose:
        print(f"[CHUNKER] {CHUNK_WORDS}-word windows, {OVERLAP_WORDS}-word overlap\n")

    print("Fetching Wikipedia corpus...")
    all_docs, all_metas, all_ids = [], [], []

    for title in ARTICLES:
        try:
            page = wikipedia.page(title, auto_suggest=False)
            chunks = chunk_text(page.content)
            for i, chunk in enumerate(chunks):
                all_docs.append(chunk)
                all_metas.append({"source": title, "chunk_idx": i})
                all_ids.append(safe_id(title, i))
            word_count = len(page.content.split())
            print(f"  ✓  {title}  ({len(chunks)} chunks, {word_count:,} words)")
            if verbose:
                print(f"       chunk[0]: \"{chunks[0][:100]}...\"")
        except wikipedia.exceptions.DisambiguationError:
            print(f"  ?  {title}  (disambiguation — skipped)")
        except Exception as e:
            print(f"  ✗  {title}: {e}")
        time.sleep(0.2)

    print(f"\nEmbedding {len(all_docs)} chunks with {EMBED_MODEL} ...")
    t0 = time.time()
    embeddings = []
    for i, doc in enumerate(all_docs):
        resp = ollama.embed(model=EMBED_MODEL, input=doc)
        emb = resp.embeddings[0]
        if verbose and i == 0:
            print(f"  [EMBED] dims={len(emb)}  first values: [{emb[0]:.4f}, {emb[1]:.4f}, {emb[2]:.4f}, ...]")
        embeddings.append(emb)
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(all_docs)}")
    print(f"  Done in {time.time() - t0:.0f}s")

    col.add(documents=all_docs, embeddings=embeddings, metadatas=all_metas, ids=all_ids)
    print(f"Indexed {len(all_docs)} chunks → {CHROMA_PATH}/\n")


# ── Index management ──────────────────────────────────────────────────────────

def get_collection(rebuild: bool = False, verbose: bool = False) -> chromadb.Collection:
    if verbose:
        print(f"[CHROMA] PersistentClient at {CHROMA_PATH}/  collection={COLLECTION!r}")
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    if rebuild:
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            pass
    col = client.get_or_create_collection(COLLECTION)
    if col.count() == 0:
        fetch_and_index(col, verbose=verbose)
    else:
        print(f"Loaded cached index ({col.count()} chunks). Use --rebuild to refresh.\n")
    return col


# ── RAG query ─────────────────────────────────────────────────────────────────

def rag(question: str, col: chromadb.Collection, verbose: bool = False) -> None:
    if verbose:
        print(f"[EMBED] Embedding question with {EMBED_MODEL}...")
    q_emb = ollama.embed(model=EMBED_MODEL, input=question).embeddings[0]
    if verbose:
        print(f"  → dims={len(q_emb)}  [{q_emb[0]:.4f}, {q_emb[1]:.4f}, {q_emb[2]:.4f}, ...]\n")

    results = col.query(
        query_embeddings=[q_emb],
        n_results=TOP_K,
        include=["documents", "metadatas", "distances"],
    )
    chunks = results["documents"][0]
    metas = results["metadatas"][0]
    distances = results["distances"][0]
    sources = sorted({m["source"] for m in metas})

    print(f"Q: {question}")

    if verbose:
        print(f"\n[RETRIEVE] Top {TOP_K} chunks  (distance = L2; lower → more similar)")
        for rank, (chunk, meta, dist) in enumerate(zip(chunks, metas, distances), 1):
            print(f"  [{rank}] {meta['source']}  chunk={meta['chunk_idx']}  dist={dist:.4f}")
            print(f"       \"{chunk[:120]}...\"")
        context_words = sum(len(c.split()) for c in chunks)
        print(f"\n[PROMPT]  {len(chunks)} chunks · ~{context_words} words stuffed into context")
        print(f"[LLM]     Sending to {LLM_MODEL}...\n")
    else:
        print(f"Sources: {', '.join(sources)}")

    print("─" * 60)

    context = "\n\n---\n\n".join(chunks)
    prompt = (
        "Answer the question using only the provided context. "
        "If the context lacks enough information, say so.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\nAnswer:"
    )

    resp = ollama.chat(model=LLM_MODEL, messages=[{"role": "user", "content": prompt}])
    if verbose:
        print("[ANSWER]")
    print(resp.message.content.strip())
    print()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RAG demo — History of AI/ML")
    parser.add_argument("question", nargs="*", help="Question to answer (default: first example)")
    parser.add_argument("--rebuild", action="store_true", help="Re-fetch and re-embed the corpus")
    parser.add_argument("--all", action="store_true", help="Run all example questions")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print pipeline internals")
    args = parser.parse_args()

    col = get_collection(rebuild=args.rebuild, verbose=args.verbose)

    if args.all:
        for q in EXAMPLE_QUESTIONS:
            rag(q, col, verbose=args.verbose)
    elif args.question:
        rag(" ".join(args.question), col, verbose=args.verbose)
    else:
        rag(EXAMPLE_QUESTIONS[0], col, verbose=args.verbose)
