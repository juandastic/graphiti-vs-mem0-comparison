"""Phase 3: Story retention test — how well each system preserves a rich narrative."""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from tabulate import tabulate

load_dotenv()

from config import GROUP_ID, USER_ID, PROVIDER, MODEL, create_graphiti, create_mem0, get_search_config
from token_tracking import Mem0TokenTracker, get_graphiti_token_summary, print_graphiti_token_detail
from llm_assessment import (
    assess,
    format_graphiti_results,
    format_mem0_results,
    build_phase3_assessment_prompt,
)

STORY_PATH = Path(__file__).parent / "story_data.json"


def load_story_data() -> dict:
    with open(STORY_PATH) as f:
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

    print("\n  GRAPHITI: Ingesting story...")
    for session in sessions:
        episode_body = format_episode_body(session["messages"])
        ref_time = datetime.fromisoformat(session["reference_time"])

        print(f"    Processing: {session['id']}...")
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
        print(f"      Done in {elapsed:.0f}ms — {len(result.nodes)} nodes, {len(result.edges)} edges")


async def graphiti_search(graphiti, query: str) -> dict:
    config = get_search_config()
    results = await graphiti.search_(query, config=config, group_ids=[GROUP_ID])
    return {"edges": results.edges, "nodes": results.nodes}


async def graphiti_dump_all_edges(graphiti) -> list[dict]:
    result = await graphiti.driver.execute_query(
        "MATCH (s:Entity)-[e:RELATES_TO]->(t:Entity) WHERE s.group_id = $group_id "
        "RETURN s.name AS source, e.name AS relation, t.name AS target, "
        "e.fact AS fact, e.valid_at AS valid_at, e.invalid_at AS invalid_at "
        "ORDER BY s.name, t.name",
        group_id=GROUP_ID,
    )
    return [dict(r) for r in (result[0] if isinstance(result, tuple) else result)]


# ── Mem0 ───────────────────────────────────────────────────────────

def ingest_mem0(memory, sessions: list[dict]):
    print("\n  MEM0: Ingesting story...")
    for session in sessions:
        messages = [{"role": msg["role"], "content": msg["content"]} for msg in session["messages"]]

        print(f"    Processing: {session['id']}...")
        start = time.monotonic()

        result = memory.add(messages=messages, user_id=USER_ID)

        elapsed = (time.monotonic() - start) * 1000
        n_results = len(result.get("results", []))
        print(f"      Done in {elapsed:.0f}ms — {n_results} memory actions")


def mem0_search(memory, query: str) -> dict:
    results = memory.search(query=query, user_id=USER_ID, limit=10)
    return {
        "memories": results.get("results", []),
        "relations": results.get("relations", []),
    }


def mem0_dump_all(memory) -> tuple[list, list]:
    all_data = memory.get_all(user_id=USER_ID)
    return all_data.get("results", []), all_data.get("relations", [])


# ── Main ───────────────────────────────────────────────────────────

async def main():
    story_data = load_story_data()
    sessions = story_data["sessions"]
    queries = story_data["retrieval_queries"]

    print("\n" + "#" * 80)
    print("#" + " PHASE 3: STORY RETENTION TEST ".center(78) + "#")
    print("#" * 80)
    print(f"\n  Provider: {PROVIDER} | Model: {MODEL}")
    print(f"  Story: '{sessions[0]['title']}' ({len(sessions[0]['messages'])} messages)")
    print(f"  Retrieval queries: {len(queries)}")

    # Initialize — connect to existing data from Phase 1
    print("\n  Connecting to Graphiti...")
    graphiti = await create_graphiti()
    graphiti.llm_client.token_tracker.reset()

    print("  Connecting to Mem0...")
    mem0 = create_mem0()
    mem0_tracker = Mem0TokenTracker()
    mem0_tracker.patch(mem0)

    # Ingest the story (additive — Phase 1 data stays)
    await ingest_graphiti(graphiti, sessions)
    ingest_mem0(mem0, sessions)

    # ── What each system extracted ──
    print("\n" + "=" * 80)
    print("  WHAT EACH SYSTEM EXTRACTED FROM THE STORY")
    print("=" * 80)

    # Count story-related edges in Graphiti
    story_keywords = [
        "forest", "camping", "parque", "arrayanes", "clearing", "campfire",
        "tomás", "tomas", "dr. vega", "vega", "emdr", "smoke", "beetle",
        "sofia", "frozen", "rigid", "nonverbal", "shutdown", "trigger",
        "guilt", "separated", "separation", "marriage", "pixel",
    ]

    all_edges = await graphiti_dump_all_edges(graphiti)
    story_edges = [
        e for e in all_edges
        if any(kw in (e.get("fact") or "").lower() for kw in story_keywords)
        or any(kw in (e.get("source") or "").lower() for kw in story_keywords)
        or any(kw in (e.get("target") or "").lower() for kw in story_keywords)
    ]

    m_memories, m_relations = mem0_dump_all(mem0)
    story_memories = [
        m for m in m_memories
        if any(kw in (m.get("memory") or "").lower() for kw in story_keywords)
    ]

    print(f"\n  Graphiti: {len(story_edges)} story-related edges (of {len(all_edges)} total)")
    for e in story_edges[:8]:
        print(f"    - [{e.get('source', '?')} → {e.get('target', '?')}] {truncate(e.get('fact', ''), 80)}")

    print(f"\n  Mem0: {len(story_memories)} story-related memories (of {len(m_memories)} total)")
    for m in story_memories[:8]:
        print(f"    - {truncate(m.get('memory', ''), 90)}")
    if not story_memories:
        print("    (no story-related memories found in vector store)")

    # ── Retrieval test ──
    print("\n" + "=" * 80)
    print("  RETRIEVAL TEST")
    print("=" * 80)

    query_results = []
    for q in queries:
        print(f"\n  Query: \"{q['query']}\" ({q['label']})")

        g_res = await graphiti_search(graphiti, q["query"])
        m_res = mem0_search(mem0, q["query"])

        g_fmt = format_graphiti_results(g_res["edges"], g_res["nodes"])
        m_fmt = format_mem0_results(m_res["memories"], m_res["relations"])

        print(f"    Graphiti ({len(g_res['edges'])} edges, {len(g_res['nodes'])} nodes):")
        for e in g_res["edges"][:3]:
            status = " [OUTDATED]" if e.invalid_at else ""
            print(f"      - {truncate(e.fact, 85)}{status}")

        print(f"    Mem0 ({len(m_res['memories'])} memories, {len(m_res['relations'])} relations):")
        for m in m_res["memories"][:3]:
            print(f"      - {truncate(m.get('memory', ''), 85)}")
        for r in m_res["relations"][:2]:
            src = r.get("source", "?")
            rel = r.get("relationship", "?")
            dst = r.get("destination", r.get("target", "?"))
            print(f"      [{src} → {rel} → {dst}]")

        query_results.append({
            "label": q["label"],
            "query": q["query"],
            "expected": q["expected"],
            "graphiti_formatted": g_fmt,
            "mem0_formatted": m_fmt,
        })

    # ── LLM Assessment ──
    print("\n" + "=" * 80)
    print("  LLM ASSESSMENT: Narrative Retention")
    print("=" * 80)

    prompt = build_phase3_assessment_prompt(
        query_results,
        g_story_count=len(story_edges),
        m_story_count=len(story_memories),
    )

    print("\n  Generating assessment...")
    assessment = assess(prompt)
    print(f"\n{assessment}")

    # ── Token usage ──
    print("\n" + "=" * 80)
    print("  TOKEN USAGE (Phase 3 only)")
    print("=" * 80)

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
    print("\n  Phase 3 complete.\n")


if __name__ == "__main__":
    asyncio.run(main())
