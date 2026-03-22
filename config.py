"""Shared configuration for Graphiti and Mem0 initialization."""

import os

from dotenv import load_dotenv

load_dotenv()

# ── Provider configuration ────────────────────────────────────────
# Change these to switch between providers across the entire benchmark.

PROVIDER = os.environ.get("BENCH_PROVIDER", "openai")  # "gemini" or "openai"

GEMINI_MODEL = "gemini-3-flash-preview"
GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"
GEMINI_EMBEDDING_DIMS = 768

OPENAI_MODEL = "gpt-4.1-mini"
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"
OPENAI_EMBEDDING_DIMS = 1536

# Derived from PROVIDER
MODEL = GEMINI_MODEL if PROVIDER == "gemini" else OPENAI_MODEL
EMBEDDING_MODEL = GEMINI_EMBEDDING_MODEL if PROVIDER == "gemini" else OPENAI_EMBEDDING_MODEL
EMBEDDING_DIMS = GEMINI_EMBEDDING_DIMS if PROVIDER == "gemini" else OPENAI_EMBEDDING_DIMS


# --- Graphiti ---

async def create_graphiti():
    """Create and initialize a Graphiti client connected to neo4j-graphiti."""
    from graphiti_core import Graphiti
    from graphiti_core.driver.neo4j_driver import Neo4jDriver
    from graphiti_core.llm_client.config import LLMConfig

    driver = Neo4jDriver(
        uri="bolt://localhost:7687",
        user="neo4j",
        password="comparison123",
    )
    llm_config = LLMConfig(model=MODEL)

    if PROVIDER == "gemini":
        from graphiti_core.cross_encoder.gemini_reranker_client import GeminiRerankerClient
        from graphiti_core.embedder.gemini import GeminiEmbedder, GeminiEmbedderConfig
        from graphiti_core.llm_client.gemini_client import GeminiClient

        embedder_config = GeminiEmbedderConfig(embedding_model=EMBEDDING_MODEL)
        g = Graphiti(
            graph_driver=driver,
            llm_client=GeminiClient(config=llm_config),
            embedder=GeminiEmbedder(config=embedder_config),
            cross_encoder=GeminiRerankerClient(config=llm_config),
        )
    else:
        from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
        from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
        from graphiti_core.llm_client.openai_client import OpenAIClient

        embedder_config = OpenAIEmbedderConfig(embedding_model=EMBEDDING_MODEL)
        g = Graphiti(
            graph_driver=driver,
            llm_client=OpenAIClient(config=llm_config),
            embedder=OpenAIEmbedder(config=embedder_config),
            cross_encoder=OpenAIRerankerClient(config=llm_config),
        )

    await g.build_indices_and_constraints()
    return g


# --- Mem0 ---

def create_mem0():
    """Create a Mem0 Memory client with graph + Qdrant vector store."""
    from mem0 import Memory

    if PROVIDER == "gemini":
        llm_config = {"provider": "gemini", "config": {"model": MODEL}}
        embedder_config = {"provider": "gemini", "config": {"model": EMBEDDING_MODEL}}
    else:
        llm_config = {"provider": "openai", "config": {"model": MODEL}}
        embedder_config = {
            "provider": "openai",
            "config": {"model": EMBEDDING_MODEL},
        }

    config = {
        "llm": llm_config,
        "embedder": embedder_config,
        "graph_store": {
            "provider": "neo4j",
            "config": {
                "url": "bolt://localhost:8687",
                "username": "neo4j",
                "password": "comparison123",
            },
        },
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "collection_name": "mem0_comparison",
                "host": "localhost",
                "port": 6333,
                "embedding_model_dims": EMBEDDING_DIMS,
            },
        },
    }
    return Memory.from_config(config)


# --- Graphiti search config (same as Cortex) ---

def get_search_config():
    """Edge + Node hybrid search with RRF reranking — same config Cortex uses."""
    from graphiti_core.search.search_config import SearchConfig
    from graphiti_core.search.search_config_recipes import (
        EDGE_HYBRID_SEARCH_RRF,
        NODE_HYBRID_SEARCH_RRF,
    )

    return SearchConfig(
        edge_config=EDGE_HYBRID_SEARCH_RRF.edge_config,
        node_config=NODE_HYBRID_SEARCH_RRF.node_config,
        episode_config=None,
        community_config=None,
        limit=10,
    )


# --- Shared constants ---

USER_ID = "demy"
GROUP_ID = USER_ID  # Graphiti group_id for partitioning
