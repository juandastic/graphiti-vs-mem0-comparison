# Graphiti vs Mem0: Memory Architecture Benchmark

A practical benchmark comparing two fundamentally different approaches to AI agent memory — **Graphiti** (aggregated knowledge graph) vs **Mem0** (split vector + graph) — evaluated through the lens of building a personal AI companion.

## Motivation

While building [Synapse Cortex](https://github.com/juandastic/synapse-cortex), an AI companion with deep memory powered by knowledge graphs, I needed to understand **what we actually gain (or lose) from storing semantic context and graph entities together vs separately**.

Synapse started with a [35,000-token "Master Prompt"](https://dev.to/juandastic/beyond-rag-building-an-ai-companion-with-deep-memory-using-knowledge-graphs-2e6e) that had to be manually maintained. Knowledge graphs solved this — Graphiti extracts entities, relationships, and temporal facts automatically, and the graph compiles down to a structured base context. Later, as the graph grew, I introduced [deterministic GraphRAG with budget-aware hydration](https://dev.to/juandastic/scaling-ai-memory-how-i-tamed-a-120k-token-prompt-with-deterministic-graphrag-4f85) to keep the prompt under control (120k tokens → stable ~40k).

But Cortex uses Graphiti as a vector store with LLM-powered extraction — not for multi-hop graph traversal. This raised a question: **would a lighter architecture like Mem0 produce equally good (or better) results at lower cost?**

This benchmark answers that empirically.

## What's Being Compared

| | Graphiti | Mem0 |
|--|----------|------|
| **Architecture** | Everything in one Neo4j graph. Entities have enriched summaries. Edges carry full natural-language facts with temporal fields (`valid_at`/`invalid_at`). | Vector store (Qdrant) holds atomic fact strings. Separate Neo4j graph holds thin triples (entity → relationship_type → entity). |
| **Ingestion** | ~5-6 LLM calls per episode: extract nodes, dedupe nodes, extract edges, dedupe edges, generate summaries | ~3-4 LLM calls: extract facts, decide ADD/UPDATE/DELETE, extract graph entities |
| **Search** | Hybrid: BM25 + cosine similarity + RRF reranking over edges and nodes | Parallel: vector similarity search + 1-hop graph neighbor retrieval |
| **Temporal handling** | Bitemporal — old facts marked `invalid_at`, kept for history | LLM decides DELETE/UPDATE, old values logged in SQLite |

## The Three Phases

### Phase 1: Knowledge Extraction

Ingests 4 conversations (ASD diagnosis, workplace feedback, BJJ training, family memories) and tests retrieval quality across 5 knowledge probes — factual, relational, event, emotional, and workplace queries.

**Tests**: Does co-locating semantic facts with graph entities produce better retrieval than storing them separately?

### Phase 2: Contradiction Handling

Introduces 6 life changes (new job, new belt rank, gym switch, breakup, role change, new pet) and compares pre/post retrieval for each.

**Tests**: How does each architecture handle evolving facts? Can it distinguish current from outdated information?

### Phase 3: Story Retention

Ingests a rich 14-message narrative ("the forest event" — a traumatic childhood camping trip with causal chains, sensory triggers, family dynamics, and therapy plans) and tests retrieval across 8 queries.

**Tests**: Can atomic fact extraction (Mem0) preserve narrative coherence as well as entity-linked facts (Graphiti)?

### LLM Assessment

Each phase ends with a `gemini-3-flash-preview` assessment that scores both systems on relevant dimensions (1-5 scale) and provides a verdict. The assessment model is always Gemini regardless of which provider runs the benchmark — ensuring consistent evaluation.

## Key Findings

| Phase | Graphiti | Mem0 | Winner |
|-------|----------|------|--------|
| **Phase 1** — Knowledge coverage | 4.75 | 3.25 | Graphiti — richer entity connections, less retrieval noise |
| **Phase 2** — Contradiction handling | 4.75 | 3.0 | Graphiti — `[OUTDATED]` tags vs contradictory facts side by side |
| **Phase 3** — Story retention | ~3.0* | ~4.0* | Mem0 — better sensory detail, timeline, emotional depth |

*Phase 3 scores partially truncated in output.

**Token cost**: Graphiti used **1.68x more tokens** overall (87,133 vs 51,862).

See the [full report](graphiti-vs-mem0-report.md) for detailed analysis, score tables, and architectural reflections.

## Prerequisites

- **Docker** (for Neo4j and Qdrant containers)
- **Python 3.12+**
- **API keys**: At least one of:
  - `OPENAI_API_KEY` — for OpenAI provider (default)
  - `GOOGLE_API_KEY` — for Gemini provider (also needed for LLM assessments)

## Setup

### 1. Start infrastructure

```bash
docker compose up -d
```

This starts:
- **neo4j-graphiti**: `localhost:7474` (browser) / `localhost:7687` (bolt)
- **neo4j-mem0**: `localhost:8474` (browser) / `localhost:8687` (bolt)
- **qdrant**: `localhost:6333` (API + dashboard)

> **Note**: When using the Neo4j browser at `localhost:8474`, you must manually change the bolt connection from `bolt://localhost:7687` to `bolt://localhost:8687` to see Mem0's graph.

### 2. Create virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure API keys

Create a `.env` file:

```bash
# Required for LLM assessments (always uses Gemini)
GOOGLE_API_KEY=your-google-api-key

# For OpenAI provider (default)
OPENAI_API_KEY=your-openai-api-key

# Provider selection: "openai" (default) or "gemini"
# BENCH_PROVIDER=openai
```

### 4. Run the benchmark

Phases must run in order — Phase 2 builds on Phase 1 data, Phase 3 builds on Phase 2.

```bash
# Run all three phases sequentially
python phase1_initial_load.py
python phase2_contradictions.py
python phase3_story_retention.py
```

Each phase prints progress, extraction stats, probe results, token usage, and an LLM assessment with scores.

### Switching providers

The benchmark is parameterized via `BENCH_PROVIDER`:

```bash
# OpenAI (default) — gpt-4.1-mini + text-embedding-3-small
BENCH_PROVIDER=openai python phase1_initial_load.py

# Gemini — gemini-3-flash-preview + gemini-embedding-001
BENCH_PROVIDER=gemini python phase1_initial_load.py
```

Both providers use the same model for both systems to ensure a fair comparison. The LLM assessment always uses `gemini-3-flash-preview` regardless of provider.

## Project Structure

```
comparison/
├── config.py                    # Central config: provider, models, Graphiti/Mem0 init, search config
├── docker-compose.yml           # Neo4j (x2) + Qdrant infrastructure
├── requirements.txt             # Pinned dependencies
├── seed_data.json               # Phase 1: 4 conversation sessions
├── update_data.json             # Phase 2: 2 sessions with 6 contradictions
├── story_data.json              # Phase 3: "the forest event" narrative (14 messages)
├── phase1_initial_load.py       # Phase 1: ingest, dump state, probe, assess
├── phase2_contradictions.py     # Phase 2: pre-probe, ingest updates, post-probe, assess
├── phase3_story_retention.py    # Phase 3: ingest story, extraction count, retrieval test, assess
├── llm_assessment.py            # Shared LLM assessment utility (always Gemini)
├── token_tracking.py            # Token usage tracking for both systems
├── results.md                   # Raw output from a benchmark run
├── graphiti-vs-mem0-report.md   # Full technical report with benchmark results
└── README.md                    # This file
```

## Dashboards

While running the benchmark, you can inspect the data visually:

| Dashboard | URL | What you see |
|-----------|-----|--------------|
| Neo4j Browser (Graphiti) | http://localhost:7474/browser/ | Entities, edges with NL facts, temporal fields |
| Neo4j Browser (Mem0) | http://localhost:8474/browser/ | Thin triples with semantic relationship types |
| Qdrant Dashboard | http://localhost:6333/dashboard | Vector memories with embedding proximity visualization |

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `graphiti-core[google-genai]` | 0.28.2 | Graphiti knowledge graph engine |
| `mem0ai` | 1.0.7 | Mem0 memory framework |
| `google-genai` | 1.68.0 | Gemini API client (assessments + optional provider) |
| `qdrant-client` | 1.17.1 | Qdrant vector store client |
| `neo4j` | 6.1.0 | Neo4j driver |
| `langchain-neo4j` | 0.8.0 | Required by Graphiti for Neo4j integration |
| `rank-bm25` | 0.2.2 | BM25 keyword search |
| `tabulate` | 0.10.0 | Table formatting for terminal output |

## Known Issues

- **Mem0 JSON parsing with Gemini**: Gemini's thinking mode can leak into JSON responses causing `Unterminated string` errors during extraction ([mem0#3918](https://github.com/mem0ai/mem0/issues/3918)). Using OpenAI avoids this. With Gemini, some sessions may silently fail to extract memories.
- **Mem0 `reset()` doesn't clear Neo4j**: `memory.reset()` only clears the vector store and SQLite history. The scripts manually run `MATCH (n) DETACH DELETE n` on Mem0's Neo4j instance.
- **Non-deterministic results**: LLM extraction, embedding similarity, and RRF reranking all introduce variability between runs. Scores represent one snapshot.

## Related

- [Synapse Cortex](https://github.com/juandastic/synapse-cortex) — The AI companion backend that motivated this benchmark
- [Beyond RAG: Building an AI Companion with Deep Memory Using Knowledge Graphs](https://dev.to/juandastic/beyond-rag-building-an-ai-companion-with-deep-memory-using-knowledge-graphs-2e6e) — How Synapse uses knowledge graphs instead of traditional RAG
- [Scaling AI Memory: How I Tamed a 120K-Token Prompt with Deterministic GraphRAG](https://dev.to/juandastic/scaling-ai-memory-how-i-tamed-a-120k-token-prompt-with-deterministic-graphrag-4f85) — The hydration v2 + deterministic GraphRAG architecture that depends on co-located semantic + graph data

## License

MIT
