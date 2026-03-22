"""Phase 1: Load seed data into both Graphiti and Mem0, compare knowledge extraction."""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from tabulate import tabulate

load_dotenv()

from config import GROUP_ID, USER_ID, PROVIDER, MODEL, EMBEDDING_MODEL, create_graphiti, create_mem0, get_search_config
from token_tracking import Mem0TokenTracker, get_graphiti_token_summary, print_graphiti_token_detail
from llm_assessment import (
    assess,
    format_graphiti_results,
    format_mem0_results,
    build_phase1_assessment_prompt,
)

SEED_PATH = Path(__file__).parent / "seed_data.json"

KNOWLEDGE_PROBES = [
    {"label": "Factual", "query": "What is Demy's diagnosis?"},
    {"label": "Relational", "query": "Who is Noa and what is their relationship to Demy?"},
    {"label": "Event", "query": "What happened at the BJJ promotion ceremony?"},
    {"label": "Emotional", "query": "What is Demy's relationship with their mother Elena?"},
    {"label": "Workplace", "query": "What feedback did Marco give Demy?"},
]


def load_seed_data() -> dict:
    with open(SEED_PATH) as f:
        return json.load(f)


def format_episode_body(messages: list[dict]) -> str:
    parts = []
    for msg in messages:
        role = "User" if msg["role"] == "user" else "Assistant"
        parts.append(f"{role}: {msg['content']}")
    return "\n\n".join(parts)


def truncate(text: str, max_len: int = 80) -> str:
    if not text:
        return "—"
    return text if len(text) <= max_len else text[: max_len - 3] + "..."


# ── Graphiti ───────────────────────────────────────────────────────

async def ingest_graphiti(graphiti, sessions: list[dict]):
    from graphiti_core.nodes import EpisodeType

    print("\n" + "=" * 60)
    print("  GRAPHITI: Ingesting sessions")
    print("=" * 60)

    for session in sessions:
        episode_body = format_episode_body(session["messages"])
        ref_time = datetime.fromisoformat(session["reference_time"])

        print(f"\n  Processing: {session['id']} ({session['title']})...")
        start = time.monotonic()

        result = await graphiti.add_episode(
            name=f"session_{session['id']}",
            episode_body=episode_body,
            source=EpisodeType.message,
            source_description=f"Chat session: {session['title']}",
            group_id=GROUP_ID,
            reference_time=ref_time,
        )

        elapsed = (time.monotonic() - start) * 1000
        print(f"    Done in {elapsed:.0f}ms — {len(result.nodes)} nodes, {len(result.edges)} edges")

    print("\n  Graphiti ingestion complete.")


async def dump_graphiti(graphiti) -> tuple[list, list]:
    result = await graphiti.driver.execute_query(
        "MATCH (n:Entity) WHERE n.group_id = $group_id "
        "RETURN n.name AS name, n.summary AS summary ORDER BY n.name",
        group_id=GROUP_ID,
    )
    nodes = [dict(r) for r in (result[0] if isinstance(result, tuple) else result)]

    result = await graphiti.driver.execute_query(
        "MATCH (s:Entity)-[e:RELATES_TO]->(t:Entity) WHERE s.group_id = $group_id "
        "RETURN s.name AS source, e.name AS relation, t.name AS target, "
        "e.fact AS fact, e.valid_at AS valid_at, e.invalid_at AS invalid_at "
        "ORDER BY s.name, t.name",
        group_id=GROUP_ID,
    )
    edges = [dict(r) for r in (result[0] if isinstance(result, tuple) else result)]

    return nodes, edges


async def graphiti_search(graphiti, query: str) -> dict:
    """Search Graphiti with edge+node hybrid config (same as Cortex)."""
    config = get_search_config()
    results = await graphiti.search_(query, config=config, group_ids=[GROUP_ID])
    return {"edges": results.edges, "nodes": results.nodes}


# ── Mem0 ───────────────────────────────────────────────────────────

def ingest_mem0(memory, sessions: list[dict]):
    print("\n" + "=" * 60)
    print("  MEM0: Ingesting sessions")
    print("=" * 60)

    for session in sessions:
        messages = [{"role": msg["role"], "content": msg["content"]} for msg in session["messages"]]

        print(f"\n  Processing: {session['id']} ({session['title']})...")
        start = time.monotonic()

        result = memory.add(messages=messages, user_id=USER_ID)

        elapsed = (time.monotonic() - start) * 1000
        n_results = len(result.get("results", []))
        print(f"    Done in {elapsed:.0f}ms — {n_results} memory actions")

    print("\n  Mem0 ingestion complete.")


def dump_mem0(memory) -> tuple[list, list]:
    all_data = memory.get_all(user_id=USER_ID)
    return all_data.get("results", []), all_data.get("relations", [])


def mem0_search(memory, query: str) -> dict:
    """Search Mem0 with both vector and graph."""
    results = memory.search(query=query, user_id=USER_ID, limit=10)
    return {
        "memories": results.get("results", []),
        "relations": results.get("relations", []),
    }


# ── Display ────────────────────────────────────────────────────────

def print_state_summary(g_nodes, g_edges, m_memories, m_relations):
    print("\n" + "=" * 60)
    print("  EXTRACTION SUMMARY")
    print("=" * 60)

    valid_edges = [e for e in g_edges if e.get("invalid_at") is None]
    summary = [
        ["Entity nodes / Vector memories", len(g_nodes), len(m_memories)],
        ["Fact edges (valid) / Graph relations", len(valid_edges), len(m_relations)],
        ["Fact edges (total, incl. outdated)", len(g_edges), "N/A"],
    ]
    print(tabulate(summary, headers=["Metric", "Graphiti", "Mem0"], tablefmt="simple_outline"))

    # Show a few example entities/memories
    print(f"\n  Graphiti entities (sample):")
    for n in g_nodes[:5]:
        print(f"    - {n.get('name', '?')}: {truncate(n.get('summary') or '', 70)}")

    print(f"\n  Mem0 vector memories (all {len(m_memories)}):")
    for m in m_memories:
        print(f"    - {truncate(m.get('memory', ''), 80)}")


# ── Main ───────────────────────────────────────────────────────────

async def main():
    seed = load_seed_data()
    sessions = seed["sessions"]

    print("\n" + "#" * 60)
    print("#" + " PHASE 1: INITIAL LOAD ".center(58) + "#")
    print("#" * 60)
    print(f"\n  Provider: {PROVIDER} | Model: {MODEL} | Embedder: {EMBEDDING_MODEL}")
    print(f"  Seed data: {len(sessions)} sessions, user='{USER_ID}'")

    # Initialize
    print("\n  Initializing Graphiti...")
    graphiti = await create_graphiti()
    print("  Initializing Mem0...")
    mem0 = create_mem0()

    # Token tracking
    mem0_tracker = Mem0TokenTracker()
    mem0_tracker.patch(mem0)
    graphiti.llm_client.token_tracker.reset()

    # Clear previous data
    print("\n  Clearing previous data...")
    print("    Graphiti: clearing all nodes and edges...")
    await graphiti.driver.execute_query("MATCH (n) DETACH DELETE n")

    print("    Mem0: resetting vector store and graph...")
    mem0.reset()
    from neo4j import GraphDatabase
    _d = GraphDatabase.driver("bolt://localhost:8687", auth=("neo4j", "comparison123"))
    with _d.session() as s:
        s.run("MATCH (n) DETACH DELETE n")
    _d.close()

    mem0 = create_mem0()
    mem0_tracker = Mem0TokenTracker()
    mem0_tracker.patch(mem0)

    await graphiti.build_indices_and_constraints()
    graphiti.llm_client.token_tracker.reset()
    print("    Done — both systems cleared.\n")

    # ── Ingest ──
    await ingest_graphiti(graphiti, sessions)
    ingest_mem0(mem0, sessions)

    # ── Dump state ──
    g_nodes, g_edges = await dump_graphiti(graphiti)
    m_memories, m_relations = dump_mem0(mem0)
    print_state_summary(g_nodes, g_edges, m_memories, m_relations)

    # ── Knowledge probes ──
    print("\n" + "=" * 60)
    print("  KNOWLEDGE PROBES")
    print("=" * 60)

    probe_results = []
    for probe in KNOWLEDGE_PROBES:
        print(f"\n  Query: \"{probe['query']}\" ({probe['label']})")

        g_res = await graphiti_search(graphiti, probe["query"])
        m_res = mem0_search(mem0, probe["query"])

        g_fmt = format_graphiti_results(g_res["edges"], g_res["nodes"])
        m_fmt = format_mem0_results(m_res["memories"], m_res["relations"])

        print(f"\n  Graphiti ({len(g_res['edges'])} edges, {len(g_res['nodes'])} nodes):")
        for e in g_res["edges"][:3]:
            print(f"    - {truncate(e.fact, 90)}")
        for n in g_res["nodes"][:2]:
            print(f"    [entity] {n.name}: {truncate(n.summary or '', 70)}")

        print(f"\n  Mem0 ({len(m_res['memories'])} memories, {len(m_res['relations'])} relations):")
        for m in m_res["memories"][:3]:
            print(f"    - {truncate(m.get('memory', ''), 90)}")
        for r in m_res["relations"][:2]:
            src = r.get("source", "?")
            rel = r.get("relationship", "?")
            dst = r.get("destination", r.get("target", "?"))
            print(f"    [{src} → {rel} → {dst}]")

        probe_results.append({
            "label": probe["label"],
            "query": probe["query"],
            "graphiti_formatted": g_fmt,
            "mem0_formatted": m_fmt,
        })

    # ── LLM Assessment ──
    print("\n" + "=" * 60)
    print("  LLM ASSESSMENT: Knowledge Coverage")
    print("=" * 60)

    valid_edges = [e for e in g_edges if e.get("invalid_at") is None]
    invalid_edges = [e for e in g_edges if e.get("invalid_at") is not None]

    prompt = build_phase1_assessment_prompt(
        probe_results,
        g_node_count=len(g_nodes),
        g_edge_count=len(valid_edges),
        g_invalid_count=len(invalid_edges),
        m_memory_count=len(m_memories),
        m_relation_count=len(m_relations),
    )

    print("\n  Generating assessment...")
    assessment = assess(prompt)
    print(f"\n{assessment}")

    # ── Token usage ──
    print("\n" + "=" * 60)
    print("  TOKEN USAGE")
    print("=" * 60)

    g_tokens = get_graphiti_token_summary(graphiti)
    m_tokens = mem0_tracker.get_summary()

    token_table = [
        ["LLM calls", g_tokens["llm_calls"], m_tokens["llm_calls"]],
        ["Input tokens", f"{g_tokens['input_tokens']:,}", f"{m_tokens['input_tokens']:,}"],
        ["Output tokens", f"{g_tokens['output_tokens']:,}", f"{m_tokens['output_tokens']:,}"],
        ["Total tokens", f"{g_tokens['total_tokens']:,}", f"{m_tokens['total_tokens']:,}"],
    ]
    print(tabulate(token_table, headers=["Metric", "Graphiti", "Mem0"], tablefmt="simple_outline"))
    print_graphiti_token_detail(graphiti)

    await graphiti.close()
    print("\n  Phase 1 complete.\n")


if __name__ == "__main__":
    asyncio.run(main())
