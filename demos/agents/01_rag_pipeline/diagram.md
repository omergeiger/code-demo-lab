# RAG Pipeline — System Diagram

```mermaid
flowchart TD
    subgraph Indexing["Indexing  (one-time, cached to .chroma/)"]
        A[Wikipedia Articles\n~20 articles] --> B[Chunker\n400-word windows\n40-word overlap]
        B --> C[nomic-embed-text\n768-dim embeddings]
        C --> D[(ChromaDB\nHNSW index\n+ metadata)]
    end

    subgraph Query["Query  (per request)"]
        E([User Question]) --> F[nomic-embed-text\n768-dim embedding]
        F --> G[Cosine Similarity Search\nTOP_K = 5]
        D --> G
        G --> H[Top-5 Chunks\n+ source metadata]
        H --> I[Prompt Assembly\ninstruction · context · question]
        E --> I
        I --> J[llama3.2 3B\nvia Ollama]
        J --> K([Grounded Answer])
    end
```
