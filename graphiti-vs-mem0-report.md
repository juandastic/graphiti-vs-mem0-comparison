# Graphiti vs Mem0: Deep Technical Comparison

## In the Context of Synapse Cortex

**Date**: March 2026
**Author**: Juan Gomez + Claude analysis
**Reference implementation**: [Synapse Cortex](https://github.com/juandastic/synapse-cortex)
**Articles**:
- [Beyond RAG: Building an AI Companion with Deep Memory Using Knowledge Graphs](https://dev.to/juandastic/beyond-rag-building-an-ai-companion-with-deep-memory-using-knowledge-graphs-2e6e) — Why knowledge graphs replaced the 35k-token Master Prompt
- [Scaling AI Memory: How I Tamed a 120K-Token Prompt with Deterministic GraphRAG](https://dev.to/juandastic/scaling-ai-memory-how-i-tamed-a-120k-token-prompt-with-deterministic-graphrag-4f85) — The hydration v2 + deterministic GraphRAG architecture that depends on co-located semantic + graph data

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Ingestion: add_episode vs add](#2-ingestion-add_episode-vs-add)
3. [Entity & Edge Extraction](#3-entity--edge-extraction)
4. [Temporal Awareness & Fact Invalidation](#4-temporal-awareness--fact-invalidation)
5. [Storage Architecture](#5-storage-architecture)
6. [Retrieval & Search](#6-retrieval--search)
7. [Mem0 Vector Store Deep Dive](#7-mem0-vector-store-deep-dive)
8. [How Synapse Cortex Actually Uses Graphiti](#8-how-synapse-cortex-actually-uses-graphiti)
9. [What Cortex Would Gain or Lose with Mem0](#9-what-cortex-would-gain-or-lose-with-mem0)
10. [Summary Matrix](#10-summary-matrix)
11. [Conclusions & Recommendations](#11-conclusions--recommendations)
12. [Empirical Benchmark Results](#12-empirical-benchmark-results)
13. [Benchmark Reflections](#13-benchmark-reflections)

---

## 1. Architecture Overview

### Graphiti: Graph-Native

Graphiti is **graph-native**. Everything lives in the graph database — entities, relationships, episodes, and even vector embeddings (stored as node/edge properties). There is no separate vector store.

```
User Input (episode)
    │
    ▼
┌──────────────────────────┐
│   LLM Extraction Pipeline │
│  (nodes, edges, temporal) │
└──────────┬───────────────┘
           │
           ▼
┌──────────────────────────┐
│    Graph Database         │
│  (Neo4j / FalkorDB / Kuzu)│
│                           │
│  ┌─────────┐ ┌─────────┐ │
│  │ Entities │ │ Episodes│ │
│  │ (nodes)  │ │ (nodes) │ │
│  └────┬────┘ └────┬────┘ │
│       │            │      │
│  ┌────▼────┐ ┌────▼────┐ │
│  │  Edges  │ │MENTIONS │ │
│  │ (facts) │ │ (links) │ │
│  └─────────┘ └─────────┘ │
│                           │
│  Embeddings stored as     │
│  node/edge properties     │
└───────────────────────────┘
```

**Supported graph backends**: Neo4j, FalkorDB, Kuzu (embedded), Amazon Neptune

**Key files**:
- `graphiti_core/graphiti.py` — main entry point
- `graphiti_core/nodes.py`, `edges.py` — data models
- `graphiti_core/driver/` — database driver abstraction

### Mem0: Vector-Native with Optional Graph

Mem0 is **vector-native**. The primary store is a vector database holding atomic facts with embeddings. The graph is an optional add-on that runs as a **completely independent parallel system**.

```
User Input (messages)
    │
    ├──────────────────────────────┐
    │ Thread 1                     │ Thread 2
    ▼                              ▼
┌──────────────────┐    ┌──────────────────┐
│  Vector Pipeline  │    │  Graph Pipeline   │
│                   │    │  (optional)       │
│  LLM extracts    │    │  LLM extracts     │
│  atomic facts     │    │  entities +       │
│       │           │    │  relationships    │
│       ▼           │    │       │           │
│  LLM decides      │    │       ▼           │
│  ADD/UPDATE/DELETE │    │  Neo4j/Memgraph   │
│       │           │    │  (thin triples)   │
│       ▼           │    └──────────────────┘
│  Vector DB        │
│  (23 backends)    │
│       │           │
│       ▼           │
│  SQLite History   │
└──────────────────┘
```

**Supported vector backends**: Qdrant, Pinecone, Chroma, FAISS, Milvus, Weaviate, Supabase, MongoDB, Elasticsearch, OpenSearch, PgVector, Redis, Cassandra, Databricks, Azure MySQL, Azure AI Search, Turbopuffer, S3 Vectors, Upstash, Vertex AI, Neptune Analytics, Langchain wrapper

**Supported graph backends**: Neo4j, Memgraph, Neptune, Kuzu, Apache AGE

**Key files**:
- `mem0/memory/main.py` — main `Memory` class
- `mem0/memory/graph_memory.py` — graph implementation
- `mem0/configs/prompts.py` — all LLM prompts
- `mem0/memory/storage.py` — SQLite history

### Fundamental Difference

| | Graphiti | Mem0 |
|---|---|---|
| The graph IS the store | Yes | No — graph is a parallel add-on |
| Embeddings live where? | Inside graph DB as node/edge properties | In the vector DB (separate from graph) |
| Can run without graph DB? | No | Yes — vector-only is the default |
| Vector and graph share state? | N/A (unified) | No — they are completely independent, can drift out of sync |

### Graph Architecture: How Each System Models Knowledge

Beyond the storage-layer differences, Graphiti and Mem0 architect the graph itself in fundamentally different ways — how they use node labels, edge types, and where semantic information lives.

**Graphiti: Tags + Rich Metadata on Nodes and Edges**

Graphiti uses a **tag-based** approach for node typing. Rather than creating distinct Neo4j labels per concept category, all entity nodes share the same base label (`Entity`) and are differentiated through a `labels` property — essentially tags. The real richness lives in the **metadata on both nodes and edges**:

- **Nodes** carry: `name`, `summary` (LLM-generated description that evolves over time), `group_id`, `created_at`, `name_embedding` (vector for name similarity), and type labels as tags.
- **Edges** carry: `name` (relationship type like `SPARRED_AGAINST`), `fact` (a full natural-language sentence describing the relationship, e.g., *"The User successfully hit a sweep against a bigger guy during live sparring"*), `fact_embedding` (vector embedding of the fact for semantic search), `valid_at`, `invalid_at` (temporal bounds), `episodes` (provenance — which episodes sourced this fact), `created_at`, and `group_id`.

This means the graph is **semantically dense** — you can search by edge meaning, trace facts back to their source episodes, and query temporal validity, all within the graph itself. The edge is not just a connector; it is a **fact container** with its own searchable embedding.

In practice, a Graphiti Neo4j instance will show just `Entity` and `Episodic` as node labels, with `MENTIONS` and `RELATES_TO` as the only relationship types. The semantic specificity (e.g., `SPARRED_AGAINST`, `DIAGNOSED_WITH`) lives in the edge's `name` property, not in the Neo4j relationship type. This keeps the graph schema simple while allowing unlimited relationship semantics through metadata.

**Mem0: Semantic Relationship Types + Category Labels — Lean Graph, Vector Elsewhere**

Mem0 takes the opposite approach. It uses **distinct Neo4j labels per concept category** (e.g., `person`, `profession`, `diagnosis`, `behavior`, `martial_arts_technique`, `sport`, `sensory_trigger`, `biological_system`, etc.) and **semantic relationship types directly as Neo4j edge labels** (e.g., `diagnosed_with`, `trains_at`, `practiced`, `experienced`, `friend_of`, `mother_of`, `teased`, `promoted_to`, etc.).

This produces a much more granular, ontology-like schema — a typical Mem0 graph can have 30+ distinct node labels and 70+ relationship types.

However, Mem0's graph is **semantically lean**. Beyond the relationship type name and the node concept name, the graph carries minimal metadata:
- **Nodes** store: the concept name and its category label. No summaries, no descriptions, no embeddings within the graph.
- **Edges** store: a timestamp. No fact sentences, no embeddings, no provenance, no temporal validity windows.

The vector embeddings that enable semantic search live entirely in the **separate vector store** (Qdrant, Pinecone, etc.), not in the graph. This means the graph is useful for structural traversal (e.g., "find all entities connected to `demy` via `diagnosed_with`") but cannot be searched semantically on its own. To answer "what happened during live sparring?", Mem0 must go to the vector store — the graph edge `performs → live_sparring` contains no narrative detail.

**However, this doesn't mean Mem0 lacks semantic richness — it just lives elsewhere.** The vector store holds condensed, LLM-summarized atomic facts as embedded chunks (e.g., *"Demy successfully hit a sweep against a bigger guy during live sparring"*). These chunks are already distilled and deduplicated by the LLM during ingestion, making them more compact than raw conversation text. In practice, Mem0's overall footprint is **lighter than Graphiti's** — not only is the graph thinner, but the vector store's semantic extraction is also leaner and more efficient. Where Graphiti stores full fact sentences, embeddings, temporal metadata, and provenance on every edge inside a heavyweight graph, Mem0 stores a single summarized memory with its embedding in a purpose-built vector index optimized for fast similarity search. This makes Mem0 a more resource-efficient system overall, trading Graphiti's graph-internal richness for a streamlined separation of concerns: structural relationships in the graph, semantic meaning in the vector store.

**What This Means in Practice**

| Aspect | Graphiti | Mem0 |
|---|---|---|
| Node typing | Tags via `labels` property on a shared `Entity` type | Distinct Neo4j labels per category (`person`, `sport`, `diagnosis`, etc.) |
| Edge semantics | Generic `RELATES_TO` type + rich `name`/`fact`/`fact_embedding` properties | Specific Neo4j relationship types (`diagnosed_with`, `trains_at`) with minimal properties |
| Semantic search in graph | Yes — edges have fact embeddings, nodes have name embeddings | No — embeddings live in external vector store |
| Fact narratives | Stored on edges as natural-language `fact` sentences | Not stored in graph; only in vector store as atomic memories |
| Provenance | Edges link to source `episodes` | Not tracked in graph |
| Temporal metadata on edges | `valid_at` / `invalid_at` windows | Timestamp only (creation time) |
| Schema complexity | Simple (2 node types, 2 edge types) with rich properties | Complex (30+ node labels, 77+ edge types) with thin properties |

Graphiti's approach trades schema simplicity for **depth per element** — fewer types, but each node and edge is a rich, self-contained knowledge unit with embedded semantics, temporal bounds, and provenance. Mem0's approach is **lighter end-to-end** — the graph encodes the ontology through its labels and relationship types while keeping elements thin, and the vector store holds condensed semantic facts in an optimized index. Mem0 won't answer semantic questions from the graph alone (it must round-trip to the vector store), but the combined system is more resource-efficient and the separation of concerns makes each layer simpler to scale independently.

---

## 2. Ingestion: add_episode vs add

### Graphiti: add_episode

The `add_episode` method orchestrates a multi-stage pipeline:

**Stage 1 — Setup & Context**
- Resolves `group_id` (database partition)
- Retrieves last N episodic nodes as context (filtered by `valid_at <= reference_time`)
- Creates an `EpisodicNode` to store the raw input with provenance metadata

**Stage 2 — Node Extraction & Deduplication**
- LLM extracts entities using structured output (type-specific prompts for messages/JSON/text)
- Entities classified into entity types (custom or default "Entity")
- LLM deduplication compares new entities against existing graph nodes via hybrid search
- Returns deduplicated nodes with UUID mapping

**Stage 3 — Edge Extraction & Resolution**
- LLM extracts fact triples with temporal metadata (`valid_at`, `invalid_at`)
- Edges resolved against existing graph context
- Contradictions detected: old edges marked invalid, not deleted
- Returns: resolved_edges, invalidated_edges, new_edges

**Stage 4 — Attribute Extraction**
- Generates/updates node summaries from new edges
- This is what makes entity descriptions richer over time

**Stage 5 — Episode Processing**
- Saves episode node
- Creates `MENTIONS` edges linking episode to entities (provenance chain)

**LLM calls per ingestion**: ~5-6 (extract nodes, dedupe nodes, extract edges, dedupe edges, attribute extraction)

**Code reference**: `graphiti_core/graphiti.py:788`

### Mem0: add

The `add()` method runs two independent threads:

**Thread 1 — Vector Store (`_add_to_vector_store`)**

1. LLM extracts atomic facts: `{"facts": ["Name is John", "Is a software engineer"]}`
2. Each fact is embedded and searched against existing vector memories (limit=5 similar per fact)
3. All existing + new facts presented to LLM with `DEFAULT_UPDATE_MEMORY_PROMPT`
4. LLM decides per fact: ADD, UPDATE, DELETE, or NONE
5. Actions applied to vector store + logged in SQLite history

**Thread 2 — Graph Store (`_add_to_graph`, optional)**

1. LLM extracts entities via tool call: `{"entities": [{"entity": "john", "entity_type": "person"}]}`
2. LLM establishes relationships: `{"entities": [{"source": "john", "relationship": "knows", "destination": "python"}]}`
3. Embedding similarity search for existing nodes (threshold: 0.7)
4. LLM decides what to soft-delete based on contradictions
5. Cypher MERGE for new nodes/relationships

**LLM calls per ingestion**: ~3-4 (extract facts, decide updates, extract entities for graph, delete detection)

**Code reference**: `mem0/memory/main.py:353`

### Key Differences

| Aspect | Graphiti | Mem0 |
|---|---|---|
| Raw input preserved? | Yes — as EpisodicNode with provenance | No — decomposed into atomic facts, original discarded |
| Entity summaries? | Yes — generated and enriched over time | No — entities are just names + embeddings |
| Edge facts? | Rich natural language: "Juan works at Company X" | Just a relationship type label: `WORKS_AT` |
| LLM calls | ~5-6 per episode | ~3-4 per add |
| Provenance chain? | Episode → MENTIONS → Entity → Edge | None |

---

## 3. Entity & Edge Extraction

### What They Have in Common

- Both use **LLM-driven extraction** (not NLP heuristics)
- Both use **structured output / tool calls** to get entities and relationships
- Both handle **self-references** ("I", "me") → resolved to user identity
- Both do **deduplication** against existing state

### Graphiti's Extraction

**Entity extraction prompts** (`graphiti_core/prompts/extract_nodes.py`):

- **For messages**: Always extracts the speaker first, disambiguates pronouns, excludes temporal info
- **For JSON**: Extracts entities from JSON structure, looks for "name" fields
- **For text**: Extracts significant entities/concepts mentioned explicitly or implicitly

LLM returns:
```python
class ExtractedEntity(BaseModel):
    name: str              # Entity name
    entity_type_id: int    # Maps to predefined entity type
```

**Edge extraction prompts** (`graphiti_core/prompts/extract_edges.py`):

LLM returns:
```python
class Edge(BaseModel):
    source_entity_name: str
    target_entity_name: str
    relation_type: str      # SCREAMING_SNAKE_CASE (e.g., WORKS_AT)
    fact: str               # Natural language: "Juan works at Company X"
    valid_at: str | None    # ISO 8601: when fact became true
    invalid_at: str | None  # ISO 8601: when fact stopped being true
```

**Entity deduplication** (`graphiti_core/prompts/dedupe_nodes.py`):
- LLM compares new entities against existing graph nodes
- Determines if they refer to "the same real-world object or concept"
- Uses the more complete name if it's a duplicate

**Edge deduplication** (`graphiti_core/prompts/dedupe_edges.py`):
- Detects duplicate facts AND contradicted facts simultaneously
- LLM judges whether facts are truly duplicates or just similar
- Returns indices of duplicates and contradicted facts with temporal handling

### Mem0's Extraction

**Entity extraction** (`mem0/graphs/tools.py`):

Uses LLM tool calls:
```json
{
  "name": "extract_entities",
  "arguments": {
    "entities": [
      {"entity": "john", "entity_type": "person"},
      {"entity": "python", "entity_type": "programming_language"}
    ]
  }
}
```

**Relationship extraction** (`mem0/graphs/utils.py`):

System prompt: `EXTRACT_RELATIONS_PROMPT`:
> "Extract only explicitly stated information from the text. Establish relationships among the entities provided. Use USER_ID as the source entity for self-references."

LLM returns:
```json
{
  "entities": [
    {"source": "john", "relationship": "knows", "destination": "python"}
  ]
}
```

**Deduplication**: Embedding similarity with configurable threshold (default 0.7). Nodes above threshold are merged via Cypher `MERGE`.

**Contradiction detection** (`DELETE_RELATIONS_SYSTEM_PROMPT`):
> "Delete a relationship only if: 1) Outdated or Inaccurate: new info is more recent. 2) Contradictory: new info conflicts. DO NOT DELETE if same relationship type exists with different nodes."

### Critical Difference: What's Stored on Edges

**Graphiti edge**:
```
source: "Juan"
target: "Company X"
relation_type: "WORKS_AT"
fact: "Juan has been working at Company X since 2020 as a senior engineer"
valid_at: 2020-01-15
invalid_at: null
fact_embedding: [0.012, -0.034, ...]
```

**Mem0 edge**:
```
source: "juan"
target: "company_x"
relationship type: "WORKS_AT"
valid: true
mentions: 3
created_at: 1710000000
```

Graphiti stores the **full natural language fact** on the edge. Mem0 stores only the **relationship type label**. This is the single most important difference for context injection — Graphiti edges carry rich, readable context; Mem0 edges carry structural metadata only.

---

## 4. Temporal Awareness & Fact Invalidation

### Graphiti: Bi-Temporal Model (First-Class Feature)

Graphiti implements a proper **bitemporal** data model with two time dimensions:

**Valid Time** — when a fact was true in the real world:
- `valid_at`: when the fact became true
- `invalid_at`: when the fact stopped being true

**Transaction Time** — when the system learned about it:
- `created_at`: when the system recorded the fact
- `expired_at`: when the system learned it was wrong

This enables:

**Edge invalidation flow**:
1. New episode contradicts existing edge
2. LLM dedup detects contradiction
3. Old edge's `invalid_at` set to current timestamp
4. Edge is NOT deleted — temporal history preserved
5. New edge created with updated `valid_at`

**Episode temporal ordering**:
- `EpisodicNode.valid_at` — when the source data was created
- `NEXT_EPISODE` edges — chronological ordering within sagas
- `retrieve_episodes()` filters by `valid_at <= reference_time`

**LLM extracts temporal info during edge extraction**:
The prompt explicitly asks for `valid_at` and `invalid_at` in ISO 8601, resolved against a `REFERENCE_TIME`. This means temporal awareness is baked into the extraction pipeline itself.

**Code references**:
- Edge model: `graphiti_core/edges.py`
- Episode model: `graphiti_core/nodes.py`
- Temporal retrieval: `graphiti_core/utils/maintenance/graph_data_operations.py`

### Mem0: Operational Temporal Tracking (Secondary Feature)

Mem0 tracks when things happened in the system, but not when facts were true in reality.

**Vector store level**:
- `created_at` (ISO 8601 UTC): when memory was created
- `updated_at` (ISO 8601 UTC): when memory was last modified
- Both stored in vector DB metadata payload

**Graph store level**:
- `created_at`, `updated_at` on relationships
- `invalidated_at`: timestamp when soft-deleted
- `valid`: boolean flag (false = historical)

**SQLite history** (`mem0/memory/storage.py`):
```sql
CREATE TABLE history (
    id TEXT PRIMARY KEY,
    memory_id TEXT,
    old_memory TEXT,        -- Previous value for UPDATE/DELETE
    new_memory TEXT,        -- New value for ADD/UPDATE
    event TEXT,             -- ADD, UPDATE, DELETE, NONE
    created_at DATETIME,
    updated_at DATETIME,
    is_deleted INTEGER,
    actor_id TEXT,
    role TEXT
);
```

Every mutation logged. Accessible via:
```python
history_records = memory.history(memory_id)
```

**Graph soft-delete**:
```cypher
MATCH (n)-[r:RELATIONSHIP]->(m)
WHERE r.valid IS NULL OR r.valid = true
SET r.valid = false, r.invalidated_at = datetime()
```

### Comparison

| Capability | Graphiti | Mem0 |
|---|---|---|
| When was a fact true in reality? | `valid_at` / `invalid_at` on edges | Not tracked |
| When did the system learn it? | `created_at` / `expired_at` | `created_at` / `updated_at` |
| Old facts preserved? | Yes — edges kept with `invalid_at` | Vector: overwritten (old in SQLite history). Graph: soft-deleted with `valid=false` |
| Temporal extraction by LLM? | Yes — LLM extracts `valid_at`/`invalid_at` during edge extraction | No — LLM doesn't extract temporal fields |
| History/audit trail? | Implicit via edge timestamps + episode provenance | Explicit SQLite table with old/new values |
| Contradiction detection? | LLM detects during edge dedup, marks `invalid_at` | LLM decides during fact update (ADD/UPDATE/DELETE) |

### What This Means in Practice

**Graphiti** knows: "Juan worked at Company X from 2020-01-15 until 2023-06-15, then moved to Company Y"

**Mem0** knows: "Juan works at Company Y" (current fact), with a SQLite history showing the old fact "Juan works at Company X" was deleted on 2023-06-15

For Synapse Cortex, the key value is **invalidation** (making outdated facts stop appearing), not bitemporal queries. Both systems handle this, but through different mechanisms.

---

## 5. Storage Architecture

### Graphiti: Unified Graph

All data lives in the graph database:

**Node types**:
- `Entity` — knowledge graph entities with labels, summaries, `name_embedding` (vector)
- `Episodic` — raw episode data with metadata (provenance)
- `Saga` — sequential episode groupings

**Edge types**:
- `RELATES_TO` — fact edges between entities (temporal, with `fact_embedding` vector)
- `MENTIONS` — provenance links from episodes to entities
- `HAS_EPISODE` / `NEXT_EPISODE` — saga structure

**Vector indexing**: Database-native vector indices (Neo4j vector index, FalkorDB index, etc.) on `name_embedding` and `fact_embedding` properties.

### Mem0: Dual System

**Vector database**: Stores atomic facts as independent entries

Each entry:
```python
{
    "id": "uuid",
    "data": "The actual memory text",
    "hash": "md5-hex",
    "created_at": "ISO8601",
    "updated_at": "ISO8601",
    "user_id": "user123",
    "agent_id": "agent456",    # Optional
    "run_id": "run789",        # Optional
    "actor_id": "actor_name",  # Optional
    "role": "user|assistant",
}
# + dense embedding vector
```

**Graph database (optional)**: Stores thin structural triples

Nodes: `name`, `embedding`, `created`, `mentions`, `user_id`
Edges: relationship type label, `created_at`, `updated_at`, `mentions`, `valid`, `invalidated_at`

**SQLite**: Complete audit log of all mutations

**Critical**: Vector and graph are **completely independent**. They run in parallel threads during `add()`, share no IDs, and can drift out of sync.

---

## 6. Retrieval & Search

### Graphiti Search

Combines multiple methods via configurable strategies:

**Available methods**:
- **BM25** (full-text keyword search)
- **Cosine similarity** (vector embedding search)
- **BFS** (breadth-first graph traversal from seed nodes)

**Reranking options**:
- RRF (Reciprocal Rank Fusion) — combines rankings from multiple methods
- Cross-Encoder (LLM-based relevance scoring)
- MMR (Maximal Marginal Relevance — balances relevance + diversity)
- Node Distance (proximity to center node)
- Episode Mentions (prioritizes recent episode context)

**Pre-built strategies** (`graphiti_core/search/search_config_recipes.py`):

| Strategy | Methods | Reranker |
|---|---|---|
| COMBINED_HYBRID_SEARCH_RRF | BM25 + Cosine | RRF |
| COMBINED_HYBRID_SEARCH_CROSS_ENCODER | BM25 + Cosine + BFS | Cross-Encoder |
| EDGE_HYBRID_SEARCH_NODE_DISTANCE | BM25 + Cosine | Node Distance |

**Search results include**:
```python
class SearchResults(BaseModel):
    edges: list[EntityEdge]      # With fact text, temporal fields
    nodes: list[EntityNode]      # With summary text
    episodes: list[EpisodicNode]
    communities: list[CommunityNode]
```

### Mem0 Search

Runs vector and graph search in parallel:

**Vector search**: Embedding similarity + optional metadata filters + optional reranking

**Reranking options**: Cohere, Sentence Transformers, HuggingFace, LLM-based, Zero Entropy

**Graph search**: Entity extraction from query → embedding similarity for node matching → 1-hop neighbor retrieval → BM25 reranking of relationships

**Advanced filtering** (vector store only):
```python
filters = {
    "user_id": "user123",
    "created_at": {"gte": "2024-03-20"},
    "role": {"in": ["user", "assistant"]},
    "AND": [{"user_id": "user123"}, {"role": "user"}],
}
```

**Return format**:
```python
{
    "results": [                    # Vector memories (rich text)
        {"id": "...", "memory": "Works at Company X", "score": 0.92, ...}
    ],
    "relations": [                  # Graph triples (thin structure)
        {"source": "juan", "relationship": "works_at", "destination": "company_x"}
    ]
}
```

### Comparison

| Aspect | Graphiti | Mem0 |
|---|---|---|
| Graph traversal (BFS/multi-hop) | Yes (configurable) | No — only 1-hop neighbors |
| Vector search | Yes (cosine similarity) | Yes (cosine similarity) |
| Keyword search | Yes (BM25) | Yes (BM25 for graph only) |
| Context in results | Rich: `edge.fact`, `node.summary` | Vector: full fact text. Graph: thin triples |
| Temporal filtering | By valid time ranges | By created_at/updated_at |
| Results unified? | Yes — single SearchResults object | No — separate `results` + `relations` arrays |

---

## 7. Mem0 Vector Store Deep Dive

This section goes deeper into Mem0's vector pipeline since it's the primary storage mechanism and the most relevant comparison point for a potential migration.

### Fact Generation

The LLM receives messages with `USER_MEMORY_EXTRACTION_PROMPT`:

> *"You are a Personal Information Organizer, specialized in accurately storing facts, user memories, and preferences."*

Categories extracted:
1. Personal preferences (likes, dislikes)
2. Important personal details (names, relationships, dates)
3. Plans and intentions (events, trips, goals)
4. Activity and service preferences
5. Health and wellness preferences
6. Professional details (job titles, career goals)
7. Miscellaneous (favorite books, movies, brands)

Output: `{"facts": ["Name is John", "Is a software engineer"]}`

Each fact becomes an independent vector entry — embedded, stored with metadata, searchable individually.

There's also `AGENT_MEMORY_EXTRACTION_PROMPT` for extracting facts about assistant behavior (used when `agent_id` is present and messages contain assistant responses).

### The Update Decision Flow

When new facts arrive, Mem0 searches for semantically similar existing memories and presents both to the LLM:

```
Existing memory:
  [{"id": "0", "text": "Is married"}]

New facts:
  ["Got divorced"]

Guidelines:
- ADD: genuinely new information
- UPDATE: same info but different/enriched
- DELETE: new fact contradicts existing
- NONE: already present, no change
```

**LLM guidelines from `DEFAULT_UPDATE_MEMORY_PROMPT`**:

- **ADD**: New information not in memory
  - Example: Old: `["User is software engineer"]`, New: `["Name is John"]` → ADD
- **UPDATE**: Same info but needs enrichment
  - Example: Old: `"Likes to play cricket"`, New: `"Loves to play cricket with friends"` → UPDATE
  - Same meaning = no change: `"Likes cheese pizza"` vs `"Loves cheese pizza"` → NONE
- **DELETE**: Contradiction
  - Example: Old: `"Dislikes cheese pizza"`, New: `"Actually loves cheese pizza"` → DELETE old, ADD new
  - But NOT if same relationship type could have multiple values
- **NONE**: Already present

### What Happens on UPDATE

1. Old text preserved in SQLite history (`old_memory` field)
2. Vector entry updated with new embedding + new text
3. Same memory ID preserved (stable reference)
4. `created_at` preserved, `updated_at` set to now
5. Session metadata (user_id, agent_id) preserved

### What Happens on DELETE

1. Old text preserved in SQLite history
2. Vector entry removed from store
3. History entry marked `is_deleted=1`
4. History queryable via `memory.history(memory_id)`

### Vector-Graph Independence

```python
# In add() — mem0/memory/main.py:441
with concurrent.futures.ThreadPoolExecutor() as executor:
    future1 = executor.submit(self._add_to_vector_store, messages, ...)
    future2 = executor.submit(self._add_to_graph, messages, ...)
```

They process the same raw messages independently. No shared IDs, no cross-references. A vector fact update does NOT trigger a graph update. They can drift out of sync.

### Unique Vector Features

- **`infer=False` mode**: Stores raw text without LLM processing — useful for bulk imports
- **Procedural memory**: Summarizes "how the agent should behave" as a distinct memory type
- **Content hash**: MD5 hash stored on each fact (available for client-side dedup, not enforced)
- **23 backend options**: From FAISS (local) to Pinecone (cloud) to S3 Vectors

---

## 8. How Synapse Cortex Actually Uses Graphiti

### The Honest Assessment

After a thorough code review of Synapse Cortex, the finding is clear: **Cortex uses Graphiti as a vector store with LLM-powered extraction, not as a graph database for structural queries.**

### Search: Vector-Like, Not Graph-Like

Cortex uses `EDGE_AND_NODE_HYBRID_SEARCH_RRF`:

```python
# app/services/graph_rag.py
EDGE_AND_NODE_HYBRID_SEARCH_RRF = SearchConfig(
    edge_config=EDGE_HYBRID_SEARCH_RRF.edge_config,
    node_config=NODE_HYBRID_SEARCH_RRF.node_config,
    episode_config=None,      # No episode traversal
    community_config=None,    # No community detection
    limit=10,
)
```

This means:
- **BM25 + cosine similarity + RRF reranking** — standard hybrid search
- **No BFS**, no graph traversal, no multi-hop
- **No episode retrieval**, no community retrieval

The actual retrieval code:

```python
# app/services/graph_rag.py
async def retrieve_graph_rag_context(graphiti, messages, user_id, included_edge_ids, included_node_ids):
    query = build_search_query(messages)
    results = await graphiti.search_(
        query,
        config=EDGE_AND_NODE_HYBRID_SEARCH_RRF,
        group_ids=[user_id],
    )
    new_edges = deduplicate_edges(results.edges, included_edge_ids)
    new_nodes = deduplicate_nodes(results.nodes, included_node_ids)
    context_block = build_context_block(new_edges, new_nodes)
    return GraphRagResult(context_block=context_block, ...)
```

### Context Injection: Flat Text Lists

```python
# app/services/graph_rag.py
def format_edges(edges: list[EntityEdge]) -> str:
    lines = []
    for edge in edges:
        verb = _format_edge_name(edge.name)
        fact = _clean_text(edge.fact)
        line = f"- ({verb}) {fact}"
        if edge.valid_at:
            line += f" [since: {edge.valid_at.strftime('%Y-%m-%d')}]"
        lines.append(line)
    return "\n".join(lines)

def format_nodes(nodes: list[EntityNode]) -> str:
    lines = []
    for node in nodes:
        summary = _clean_text(node.summary)
        lines.append(f"- **{node.name}**: {summary}")
    return "\n".join(lines)
```

The LLM receives:
```
Edges:
- (works_at) Juan has been working at Company X since 2020 [since: 2020-01-15]
- (lives_in) Juan lives in Colombia

Nodes:
- **Juan**: Software engineer based in Colombia, interested in AI and knowledge graphs
- **Company X**: Technology company where Juan works
```

**The graph structure is invisible to the LLM.** Results are flat lists of text facts. No relationship paths, no connectivity information, no multi-hop context.

### Hydration V2: Degree-Based Sorting, Not Graph Traversal

```python
# app/services/hydration_v2.py — Cypher query
MATCH (n:Entity)-[r:RELATES_TO]-(other:Entity)
WHERE n <> other AND n.group_id = $group_id AND n.summary IS NOT NULL
WITH n, count(r) AS degree
WHERE degree >= $min_degree
RETURN n.name, n.summary, degree
ORDER BY degree DESC
```

Then a waterfill budget allocation:
1. Allocate 40% of character budget to nodes (prioritized by connection count)
2. Allocate 60% to edges (prioritized: hub-to-hub > hub-adjacent > long-tail, then by recency)

This uses **degree counting** as a heuristic for importance — not graph traversal. It's essentially: "entities mentioned in many facts are probably more important."

### Ingestion: Simple Episode Call

```python
# app/services/ingestion.py
result = await self.graphiti.add_episode(
    name=episode_name,
    episode_body=episode_content,
    source=EpisodeType.message,
    source_description="Chat conversation from Synapse AI Chat application",
    group_id=request.userId,
    reference_time=datetime.fromtimestamp(request.metadata.sessionEndedAt / 1000),
)
```

No custom entity types. No multi-episode strategies. Just pass the chat session and let Graphiti handle extraction.

### Correction Flow: Episode-Based

```python
# app/services/notion_correction.py
result = await self._graphiti.add_episode(
    name="notion_correction",
    episode_body=episode_body,
    source=EpisodeType.text,
    source_description=f"User correction from Notion review ({item.category_name})",
    group_id=group_id,
    reference_time=datetime.now(),
    custom_extraction_instructions=extraction_instructions,
)
```

Corrections go through the same `add_episode()` pipeline. Graphiti's internal contradiction detection handles invalidation automatically.

### Zero Graph Traversal

Search across the entire codebase for graph-specific operations:
- `traverse`, `neighbor`, `hop`, `bfs`, `dfs`, `path` → **0 matches**
- `connectivity` → 1 match: `driver.verify_connectivity()` (health check, not retrieval)
- `cluster` → **0 matches** in retrieval code

### What Cortex Actually Benefits From

The four things Graphiti provides that Cortex actively uses:

1. **LLM entity extraction + deduplication** — "Juan", "Juan Gomez", "JG" merge into one node
2. **Rich text on edges and nodes** — `edge.fact` and `node.summary` carry the actual context
3. **Fact invalidation** — contradictions detected via episode processing, old edges marked invalid
4. **Degree-based importance** — connection count used as a proxy for entity relevance in hydration

What Cortex does NOT use:
- Multi-hop traversal
- Graph path queries
- Episodic retrieval
- Saga ordering
- BFS search method

---

## 9. What Cortex Would Gain or Lose with Mem0

### What You'd LOSE

#### 1. Entity Summaries That Improve Over Time (HIGH IMPACT)

Graphiti's `node.summary` gets richer with each deduplication cycle. When a new episode mentions "Juan" and Graphiti deduplicates it against the existing "Juan" node, it regenerates the summary incorporating new information.

Your `format_nodes` function injects `**{node.name}**: {summary}` — this has no direct Mem0 equivalent. Mem0 stores atomic facts independently; there's no entity-level summary that grows.

**Workaround**: You could aggregate all facts related to an entity name, but you'd need to build this yourself.

#### 2. Structured Fact Format (MEDIUM IMPACT)

Graphiti gives you `edge.fact` ("Juan works at Company X") + `edge.name` ("WORKS_AT") + connected entities (source/target node names). This structure lets you format context with verbs: `- (works_at) Juan has been working at Company X`.

Mem0 vector store gives you standalone strings ("Works at Company X") with no entity anchoring or relationship type.

**Workaround**: The standalone facts are still readable. Your format would change from categorized edges to a flat fact list, but the information content is similar.

#### 3. Hydration V2 Waterfill (HIGH IMPACT)

Your budget allocation relies on node degree (connection count) to prioritize hub entities. Mem0's vector store has no concept of connections between facts — every fact is isolated.

**Workaround**: Use mention frequency, recency, or a scoring heuristic instead of degree. Mem0's `mentions` counter on graph nodes could partially substitute, but since vector and graph are independent, this gets messy.

#### 4. Implicit Dedup via Entity Resolution (MEDIUM IMPACT)

Graphiti merges duplicate entities at ingestion time (LLM judgment). "Juan", "Juan Gomez", "JG" become one node. This consolidation prevents duplicate context in search results.

Mem0's dedup is fact-level, not entity-level. You might get both "Juan likes coffee" and "Juan Gomez likes coffee" as separate memories.

#### 5. Provenance (LOW IMPACT for Cortex)

Graphiti traces every fact back to the episode that created it. Cortex doesn't currently use this in retrieval, but it exists if needed.

#### 6. Temporal `valid_at` Display (LOW IMPACT)

Your `format_edges` shows `[since: 2020-01-15]`. Mem0 only has `created_at` (when the system recorded it), not when the fact became true in reality.

### What You'd GAIN

#### 1. Simpler Infrastructure (HIGH IMPACT)

No Neo4j required. Mem0 works with Qdrant, Pinecone, Chroma, FAISS, or in-memory stores. Significantly cheaper to run and operate. No graph database maintenance, no Cypher queries.

#### 2. Lower LLM Cost Per Ingestion (HIGH IMPACT)

Graphiti: ~5-6 LLM calls per episode (extract nodes, dedupe nodes, extract edges, dedupe edges, attribute extraction).
Mem0: ~2-3 LLM calls for vector-only (extract facts, decide updates). Even with graph enabled: ~3-4 calls.

For a chat application processing many sessions, this cost difference compounds.

#### 3. Smart Fact-Level Updates (MEDIUM IMPACT)

The "married → divorced" flow works well in Mem0. The LLM reasons about contradictions naturally:
- Same meaning → NONE (no change)
- Enrichment → UPDATE (more specific)
- Contradiction → DELETE old + ADD new
- Multiple values → both kept (likes pizza AND likes burgers)

No temporal fields needed — the LLM just reasons about semantic relationships.

#### 4. Clean Audit Trail (MEDIUM IMPACT)

SQLite history with `old_memory → new_memory` for every mutation. Your Notion export could show "changed from X to Y on date Z" more explicitly than Graphiti's edge invalidation timestamps.

#### 5. Standalone Facts Without Entity Overhead (MEDIUM IMPACT)

"Likes coffee", "Prefers morning meetings", "Is introverted" — these don't need two entities connected by an edge. Mem0 stores them naturally as atomic facts. In Graphiti, you need `Juan → LIKES → Coffee`, which creates an entity node for "Coffee" with a summary, embedding, etc.

#### 6. 23 Vector Backend Options (MEDIUM IMPACT)

Deploy flexibility. Switch from Qdrant to FAISS to Pinecone without changing application code.

#### 7. Raw Storage Mode (LOW IMPACT)

`infer=False` stores text without LLM processing. Useful for bulk imports or when you want to control extraction yourself.

#### 8. Procedural Memory (LOW IMPACT)

Distinct `procedural_memory` type summarizes "how the agent should behave with this user." Could be useful for personality adaptation in Synapse's chat agent.

### What Would Stay Roughly the Same

- **Retrieval quality**: You're already doing BM25 + cosine with RRF. Mem0 does cosine + optional reranking. Similar results for your use case.
- **Correction flow**: Instead of `add_episode()` with correction text, you'd call `add()`. Mem0's LLM detects contradictions and updates/deletes accordingly.
- **User scoping**: Both filter by `user_id`/`group_id`.
- **Invalidation**: Both handle "I no longer want X" — Graphiti via edge `invalid_at`, Mem0 via LLM DELETE decision.

### Impact on Key Cortex Features

| Cortex Feature | With Graphiti (current) | With Mem0 Vector |
|---|---|---|
| **Per-turn GraphRAG** | BM25 + cosine → rich facts + entity summaries | Cosine + reranking → fact strings (no entity summaries) |
| **Hydration V2** | Degree-based waterfill with hub prioritization | Would need redesign — no degree concept. Use recency/frequency instead |
| **Notion Export** | Graph entities mapped to Notion categories | Could use fact clustering or LLM categorization instead |
| **Correction Flow** | `add_episode()` with contradiction detection | `add()` with LLM UPDATE/DELETE decision |
| **Context Block** | Categorized: edges (facts) + nodes (summaries) | Flat: list of fact strings |
| **Ingestion** | ~5-6 LLM calls per session | ~2-3 LLM calls per session |
| **Infrastructure** | Neo4j + application server | Vector DB only (or even in-memory) |

---

## 10. Summary Matrix

| Feature | Graphiti | Mem0 |
|---|---|---|
| Architecture | Graph-native + embedded vectors | Vector-native + optional graph |
| Temporal model | Bitemporal (valid time + transaction time) | Transaction time only |
| Entity extraction | LLM + custom typed schemas | LLM + freeform types |
| Entity enrichment | Summaries that improve over dedup cycles | No entity summaries |
| Edge content | Rich natural language `fact` field | Relationship type label only (graph); full text (vector) |
| Deduplication | LLM semantic judgment (entity + edge level) | Embedding similarity threshold (fact level) |
| Provenance | Full: episode → entity → edge chain | None |
| Graph traversal | Multi-hop BFS available | 1-hop neighbors only |
| Vector store options | Embedded in graph DB | 23 standalone backends |
| Graph DB options | Neo4j, FalkorDB, Kuzu, Neptune | Neo4j, Memgraph, Kuzu, Neptune, Apache AGE |
| Raw storage mode | No (always LLM-processed) | Yes (`infer=False`) |
| LLM cost per ingestion | ~5-6 calls | ~2-3 calls (vector only) |
| Audit trail | Implicit via timestamps + provenance | Explicit SQLite with old/new values |
| Fact invalidation | Edge `invalid_at` timestamp | LLM DELETE decision + SQLite history |
| Standalone facts | Need entity pair for every edge | Natural — facts are independent |
| Procedural memory | No | Yes |

---

## 11. Conclusions & Recommendations

### The Core Insight

Graphiti and Mem0 solve the same problem — persistent memory for AI agents — but from opposite directions:

- **Graphiti** is a **knowledge graph with vector capabilities**. It excels at structured entity modeling, temporal reasoning, and rich context that improves over time. The tradeoff is complexity (Neo4j dependency) and cost (~5-6 LLM calls per ingestion).

- **Mem0** is a **vector store with optional graph structure**. It excels at simplicity, flexibility (23 backends), and smart fact-level management. The tradeoff is no entity enrichment, thin graph content, and independent (potentially drifting) stores.

### For Synapse Cortex Specifically

Cortex uses Graphiti as a vector store with LLM-powered extraction — not as a graph database. The graph traversal and multi-hop capabilities that distinguish Graphiti are unused.

**What Cortex actually depends on**:
1. Rich `edge.fact` and `node.summary` text for context injection
2. Degree-based importance ranking for hydration budget allocation
3. Automatic contradiction detection and invalidation
4. Entity deduplication across sessions

Of these, (1) is the most impactful and the hardest to replicate with Mem0. The entity summaries that grow richer over time are a unique Graphiti feature that directly improves agent context quality.

### When Mem0 Vector-Only Makes More Sense

- If you want simpler infrastructure (no Neo4j)
- If LLM cost per ingestion matters (2-3 calls vs 5-6)
- If your facts are mostly standalone (preferences, details) rather than entity relationships
- If you don't need entity-level summaries
- If you want maximum backend flexibility

### When Graphiti Remains the Better Choice

- If entity enrichment over time matters for your agent's context quality
- If you plan to eventually use graph traversal or multi-hop reasoning
- If provenance tracking matters (tracing facts back to source conversations)
- If your hydration strategy depends on graph structure (degree, connectivity)

### A Possible Middle Path

Consider whether Cortex could benefit from using Graphiti's graph capabilities more fully — the features are there but unused:

- **BFS search** could find related context that keyword + embedding search misses
- **Episode retrieval** could provide conversation history context

Before switching to Mem0 for simplicity, it may be worth exploring whether using more of Graphiti's existing capabilities would add value first. The infrastructure cost is already paid — the question is whether the unused features could improve the user experience.

**Empirical validation**: The benchmark results in Section 12 confirm these theoretical tradeoffs with real data — Graphiti's richer extraction proved superior for relational and temporal queries, while Mem0's atomic facts excelled at capturing narrative detail and emotional content. See Section 13 for architectural reflections on what these findings mean for Synapse Cortex.

### Questions Worth Exploring Further

1. ~~**Cost analysis**: How many LLM calls does Cortex make per session today? What would the savings be with Mem0?~~ → **Answered in Section 12**: Graphiti uses ~1.68x more tokens than Mem0 across ingestion phases.
2. **Entity summary quality**: How much does `node.summary` enrichment actually improve agent responses vs raw facts?
3. **Hydration alternatives**: Could recency + frequency-based hydration match degree-based quality?
4. **Graph feature adoption**: What would it take to add BFS to Cortex's retrieval?
5. **Hybrid approach**: Could you use Mem0's vector store for fast, cheap fact storage while keeping Graphiti for structured entity modeling?

---

## 12. Empirical Benchmark Results

### Setup

A 3-phase benchmark was run comparing both systems under identical conditions:

- **LLM Provider**: OpenAI (`gpt-4.1-mini` for extraction, `text-embedding-3-small` for embeddings)
- **Graphiti search**: `search_()` with edge+node hybrid RRF — same `SearchConfig` Cortex uses (combining `EDGE_HYBRID_SEARCH_RRF.edge_config` + `NODE_HYBRID_SEARCH_RRF.node_config`)
- **Mem0 search**: Full parallel search — vector memories (`results`) + graph relations (`relations`)
- **LLM assessment**: `gemini-3-flash-preview` scored each dimension 1-5, consistent across all phases
- **Test data**: A fictional user "Demy" with ASD diagnosis, workplace dynamics, BJJ training, complex family history, and a traumatic childhood event

All scripts, seed data, and raw output are in the `comparison/` directory. The benchmark is parameterized to switch between OpenAI and Gemini providers via `BENCH_PROVIDER` env var.

### Phase 1: Knowledge Extraction (4 seed conversations)

Four conversations were ingested: an ASD Level 1 diagnosis, workplace feedback from tech lead Marco, a BJJ blue belt promotion at Roots MMA, and childhood memories with mother Elena.

**Extraction**:

| Metric | Graphiti | Mem0 |
|--------|----------|------|
| Entities / Vector memories | 18 | 27 |
| Fact edges / Graph relations | 18 | 45 |
| Has entity summaries? | Yes | No |
| Has NL facts on edges? | Yes | No (type labels only) |
| Has temporal fields? | Yes (`valid_at`/`invalid_at`) | No |

Mem0 extracted more atomic pieces (27 memories, 45 relations) but with thinner content per piece. Graphiti extracted fewer but richer items — each entity carries an evolving summary, each edge carries a full natural-language fact sentence with temporal metadata.

**5 Knowledge Probes**:

Five queries tested different knowledge types: factual (diagnosis), relational (Noa), event (BJJ ceremony), emotional (Elena relationship), and workplace (Marco feedback).

- **Graphiti won 4 of 5 probes** — it provided more precise, contextually connected answers for factual, relational, event, and workplace queries. Entity summaries added context that Mem0 lacked (e.g., Marco's entity summary included the 1-on-1 date and feedback details).
- **Mem0 won the emotional query** — it captured internal conflict ("struggles with conflicting feelings of love and anger") and the protective feeling toward the younger self better than Graphiti's fact-edge format.
- **Mem0's graph relations showed retrieval noise** — Elena-related triples (`elena → enrolled → demy`, `elena → is_mom_of → demy`) appeared in results for Marco, BJJ, and Noa queries where they were irrelevant. The graph search returns structural neighbors without semantic awareness of the query.
- **Mem0's vector search suffered "top-k crowding"** — emotionally heavy childhood memories (Elena/Rodrigo) bled into workplace and hobby queries, likely because those embeddings carry high emotional weight that dominates similarity rankings.

**Assessment Scores**:

| Dimension | Graphiti | Mem0 |
|-----------|----------|------|
| Fact completeness | 5 | 4 |
| Entity relations | 5 | 2 |
| Specificity | 5 | 4 |
| Retrievability | 4 | 3 |
| **Overall** | **4.75** | **3.25** |

**Token Usage (ingestion only)**:

| Metric | Graphiti | Mem0 |
|--------|----------|------|
| LLM calls | 27 | 25 |
| Input tokens | 32,540 | 20,852 |
| Output tokens | 2,092 | 4,542 |
| **Total tokens** | **34,632** | **25,394** |

Graphiti's pipeline is heavier on input (entity dedup, edge dedup, summary generation) while Mem0 is heavier on output (fact extraction produces more text per call).

### Phase 2: Contradiction Handling (6 life changes)

Six facts changed: employment (→ Maplewood startup), belt rank (blue → purple), gym (Roots MMA → Iron Flow), partner (broke up with Noa), work role (backend → full-stack), and pet (none → Pixel the cat). Both systems were probed before and after ingesting the updates.

**Key Findings**:

- **Graphiti's temporal invalidation worked well** — old facts appeared with `[OUTDATED]` tags in search results. The Noa relationship edge was clearly marked as outdated while the new Maplewood employment edge appeared as current. An LLM reading this context can easily distinguish past from present.
- **Mem0 returned contradictory facts as if both were current** — after the purple belt update, both "Got promoted to blue belt at Roots MMA" and "Got a purple belt last month" appeared side by side with no way to tell which is current.
- **Mem0 exhibited "split-brain" behavior** — for the gym change, the graph relations correctly updated to Iron Flow, but vector memories still prominently featured Roots MMA. The two independent stores drifted out of sync.
- **Both handled additive facts well** — Pixel the cat was correctly added by both systems, and Graphiti also captured the secondary effect (improved relationship with brother Rodrigo who helped pick out Pixel).
- **Graphiti preserved historical context** — the blue belt and old gym remained accessible as past facts, enabling a companion to say "I remember when you were at Roots" while knowing the current gym is Iron Flow. Mem0's inconsistent overwrite behavior (sometimes deletes old facts, sometimes doesn't) made the past/present boundary unclear.

**Assessment Scores**:

| Dimension | Graphiti | Mem0 |
|-----------|----------|------|
| Temporal handling | 5 | 2 |
| Current fact retrieval | 4 | 3 |
| Additive facts | 5 | 5 |
| Historical awareness | 5 | 2 |
| **Overall** | **4.75** | **3.0** |

**Token Usage (ingestion only)**:

| Metric | Graphiti | Mem0 |
|--------|----------|------|
| LLM calls | 14 | 22 |
| Input tokens | 24,722 | 11,598 |
| Output tokens | 879 | 2,934 |
| **Total tokens** | **25,601** | **14,532** |

### Phase 3: Story Retention ("the forest event")

A rich 14-message narrative about a traumatic childhood camping trip: family at Parque Nacional de los Arrayanes, sensory overload at a campfire, the user going nonverbal and walking into the forest, mother Elena finding them and panicking, a fight between parents that preceded their divorce, lasting sensory triggers (wood smoke, running water, someone screaming a name), guilt carried for 20 years, and current EMDR therapy plans with Dr. Vega.

**Extraction**:

| | Graphiti | Mem0 |
|--|----------|------|
| Story-related facts extracted | 16 edges | 12 memories |
| Total facts (including prior phases) | 40 edges | 51 memories |

**8 Retrieval Queries**:

Queries tested: named event ("the forest event"), causal chain (parents' separation), sensory triggers, timeline (second night), therapy (Dr. Vega + EMDR), guilt origin, Rodrigo's role, and recent park trigger.

- **Mem0 excelled at specific sensory and emotional detail** — it captured the three specific sensory triggers (wood smoke, running water, screaming a name) and the recent park incident (freezing for 5 minutes when someone yelled "SOFIA!"). Graphiti missed these specifics in retrieval.
- **Graphiti excelled at entity relationships and causal structure** — it maintained clean edges like "Elena and Tomás had a major fight during the forest event, leading to..." and "Tomás was married to Elena until their separation about a year after the forest event." These provide the structural backbone of the narrative.
- **Mem0 better preserved the timeline** — it distinguished "peaceful first day" from "sensory overload on the second night," while Graphiti's retrieval for the second night was generic (returning who went on the trip, not what happened).
- **Mem0 captured psychological depth better** — the 20-year guilt belief, the protective feeling toward the younger self, and the EMDR therapy plans with emotional nuance.
- **Graphiti's graph relations provided clean connections** — Elena → Tomás marriage/separation, User → Dr. Vega therapy relationship. Mem0's graph had messy relations (e.g., `has_brother → rodrigo's_friends`).

*Note: The Phase 3 assessment score table was truncated in the benchmark output. Partial scores showed Mem0 leading on fact completeness (5 vs 2) and Graphiti leading on entity relationships (4 vs 3).*

**Token Usage (ingestion only)**:

| Metric | Graphiti | Mem0 |
|--------|----------|------|
| LLM calls | 19 | 13 |
| Input tokens | 25,362 | 9,180 |
| Output tokens | 1,538 | 2,756 |
| **Total tokens** | **26,900** | **11,936** |

### Aggregate Token Comparison

| Phase | Graphiti | Mem0 | Ratio |
|-------|----------|------|-------|
| Phase 1 — 4 sessions | 34,632 | 25,394 | 1.36x |
| Phase 2 — 2 sessions | 25,601 | 14,532 | 1.76x |
| Phase 3 — 1 session (14 msgs) | 26,900 | 11,936 | 2.25x |
| **Total** | **87,133** | **51,862** | **1.68x** |

Graphiti consistently uses more tokens, and the ratio increases with narrative complexity — Phase 3's single rich story session cost 2.25x more than Mem0. This is driven by Graphiti's entity dedup pipeline: 16 `dedupe_edges.resolve_edge` calls in Phase 3 alone (each checking new edges against existing graph state).

---

## 13. Benchmark Reflections

### What This Benchmark Actually Measures

This benchmark does **not** test graph retrieval in the traditional sense — no BFS, no multi-hop traversal, no path queries. Both systems were searched using their standard retrieval mechanisms: Graphiti with hybrid edge+node search (BM25 + cosine + RRF), Mem0 with parallel vector + graph search.

What it *does* measure: **what you gain or lose in retrieval quality when semantic context and graph entities are stored together (Graphiti) vs separately (Mem0)**. The graph is treated as an enrichment layer for vector retrieval, not as a standalone query engine. This reflects how Synapse Cortex actually uses Graphiti today — and likely how most production companions use memory systems.

The retrieval results are also non-deterministic — LLM-based extraction, embedding similarity, and RRF reranking all introduce variability between runs. The scores represent one snapshot, not absolute rankings.

### Mem0's Fact Extraction Is Genuinely Good for Vector Retrieval

Looking at the data fairly, Mem0's approach to fact extraction — atomic LLM-summarized chunks with dedup and invalidation logic — produces high-quality vector memories. The 27 memories extracted in Phase 1 are clean, specific, and individually useful: "Feels anger about not knowing earlier, which might have prevented burnout," "At a cousin's birthday party, hid in the bathroom for 45 minutes due to loud noise." These are well-crafted atomic facts.

For a pure vector retrieval use case (similarity search against a query), Mem0's memories are arguably better-optimized than Graphiti's edge facts, which are structured around entity pairs rather than standalone readability. The Phase 3 results confirmed this — Mem0 captured sensory triggers, timeline details, and emotional nuance that Graphiti's entity-pair extraction missed.

### Co-located Semantics Enable Mixed Retrieval Strategies

The key architectural advantage of Graphiti's unified store is that entities and their semantic facts live together. This enables operations like "find the most connected nodes → pull their related facts" in a single query — which is exactly what Cortex's hydration v2 does (degree-based node selection with budget-allocated fact injection).

Mem0 has structural entities in the graph, but their related semantic content lives in the vector store. You can't go from "Elena is a high-degree node" to "here are Elena's facts" without a second search across a different store. Synapse relies on this co-location for base context construction and RAG exclusion — the [hydration v2 metadata contract](https://dev.to/juandastic/scaling-ai-memory-how-i-tamed-a-120k-token-prompt-with-deterministic-graphrag-4f85) tracks `included_node_ids` and `included_edge_ids` so that GraphRAG knows exactly which facts are already in the base prompt and skips them during retrieval. This only works because nodes and edges live in the same store — with Mem0's split architecture, you'd need to maintain cross-references between graph entities and vector memory IDs, which the two independent stores don't provide.

Evidence from the benchmark: Mem0's graph relations were often irrelevant noise (Elena triples appearing in Marco and BJJ queries), because the graph search returns structural neighbors without semantic awareness of the query intent. The graph and vector stores operate independently — they don't inform each other.

### Mem0's Cost and Efficiency Advantage

Mem0 used ~40% fewer tokens across all phases (51,862 vs 87,133). Graphiti's richer extraction pipeline — entity summaries, temporal field resolution, edge deduplication against existing graph state — is genuinely more expensive. The cost gap widens with narrative complexity (2.25x for the story session vs 1.36x for simple conversations).

However, in Phases 1 and 2, the extra cost bought measurably better retrieval quality — more precise entity connections, temporal awareness, and cross-domain linking. This is a cost-quality tradeoff: for high-volume ingestion or cost-sensitive deployments, Mem0's lighter pipeline is a legitimate advantage. For companion-quality context where every session matters, Graphiti's investment in richer extraction pays off in retrieval precision.

### Base Context + RAG for Long Tail

For a personal companion, the ideal architecture may be: pre-load important context from well-connected entities (base context / hydration), and reserve similarity search (RAG) for edge cases and long-tail knowledge that doesn't fit in the initial context window.

The Phase 1 "top-k crowding" problem in Mem0 — emotionally heavy childhood memories bleeding into workplace queries — is exactly what curated base context avoids. If the system already knows Elena, Marco, and Noa are important entities and has their facts pre-loaded, it doesn't need to re-retrieve them via similarity search (which may surface them for the wrong reasons due to emotional embedding weight).

This suggests Graphiti's architecture naturally supports a base-context-first strategy: the graph gives you the structure to know *what* to pre-load (high-degree entities), and the co-located facts give you *what to say* about those entities. With Mem0, you'd need to build this orchestration layer yourself — query the graph for structural importance, then search the vector store for related content, and hope the two stores align. Given the "split-brain" behavior observed in Phase 2 (graph updated but vector didn't, or vice versa), this alignment is not guaranteed.

The practical implication: with good base context covering the user's key entities and recent state, RAG only needs to handle the long tail — specific memories, niche details, or historical events that don't fit in the base context budget. This reduces the load on similarity search and the risk of retrieval noise, while keeping latency low for the common case where the answer is already in context.
