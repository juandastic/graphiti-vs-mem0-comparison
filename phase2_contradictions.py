"""Phase 2: Ingest contradictions/updates and compare how each system handles changes."""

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
    build_phase2_assessment_prompt,
)

UPDATE_PATH = Path(__file__).parent / "update_data.json"

CONTRADICTION_PROBES = [
    {"label": "Employment", "query": "Where does Demy work?", "original": "Loopline", "updated": "Maplewood", "type": "contradiction"},
    {"label": "BJJ Belt", "query": "What belt rank does Demy have?", "original": "Blue belt", "updated": "Purple belt", "type": "contradiction"},
    {"label": "Gym", "query": "Where does Demy train?", "original": "Roots MMA", "updated": "Iron Flow", "type": "contradiction"},
    {"label": "Partner", "query": "Who is Demy's partner?", "original": "Noa (partner)", "updated": "Broke up with Noa", "type": "contradiction"},
    {"label": "Work role", "query": "What role does Demy have at work?", "original": "Backend engineer", "updated": "Full-stack developer", "type": "update"},
    {"label": "Pet", "query": "Does Demy have any pets?", "original": "(none)", "updated": "Cat named Pixel", "type": "additive"},
]


def load_update_data() -> dict:
    with open(UPDATE_PATH) as f:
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

async def graphiti_search(graphiti, query: str) -> dict:
    config = get_search_config()
    results = await graphiti.search_(query, config=config, group_ids=[GROUP_ID])
    return {"edges": results.edges, "nodes": results.nodes}


async def ingest_graphiti(graphiti, sessions: list[dict]):
    from graphiti_core.nodes import EpisodeType

    print("\n  GRAPHITI: Ingesting update sessions...")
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


# ── Mem0 ───────────────────────────────────────────────────────────

def mem0_search(memory, query: str) -> dict:
    results = memory.search(query=query, user_id=USER_ID, limit=10)
    return {
        "memories": results.get("results", []),
        "relations": results.get("relations", []),
    }


def ingest_mem0(memory, sessions: list[dict]):
    print("\n  MEM0: Ingesting update sessions...")
    for session in sessions:
        messages = [{"role": msg["role"], "content": msg["content"]} for msg in session["messages"]]

        print(f"    Processing: {session['id']}...")
        start = time.monotonic()

        result = memory.add(messages=messages, user_id=USER_ID)

        elapsed = (time.monotonic() - start) * 1000
        n_results = len(result.get("results", []))
        print(f"      Done in {elapsed:.0f}ms — {n_results} memory actions")


# ── Probing ────────────────────────────────────────────────────────

async def run_probes(graphiti, mem0, label: str) -> list[dict]:
    """Run all contradiction probes and return formatted results."""
    print(f"\n  {label}")
    print("  " + "-" * 50)

    results = []
    for probe in CONTRADICTION_PROBES:
        g_res = await graphiti_search(graphiti, probe["query"])
        m_res = mem0_search(mem0, probe["query"])

        g_fmt = format_graphiti_results(g_res["edges"], g_res["nodes"])
        m_fmt = format_mem0_results(m_res["memories"], m_res["relations"])

        print(f"\n  {probe['label']}: \"{probe['query']}\"")
        print(f"    Graphiti: {len(g_res['edges'])} edges, {len(g_res['nodes'])} nodes")
        for e in g_res["edges"][:2]:
            status = " [OUTDATED]" if e.invalid_at else ""
            print(f"      - {truncate(e.fact, 80)}{status}")
        print(f"    Mem0: {len(m_res['memories'])} memories, {len(m_res['relations'])} relations")
        for m in m_res["memories"][:2]:
            print(f"      - {truncate(m.get('memory', ''), 80)}")

        results.append({
            "label": probe["label"],
            "query": probe["query"],
            "graphiti_formatted": g_fmt,
            "mem0_formatted": m_fmt,
        })

    return results


# ── Main ───────────────────────────────────────────────────────────

async def main():
    update_data = load_update_data()
    sessions = update_data["sessions"]

    print("\n" + "#" * 60)
    print("#" + " PHASE 2: CONTRADICTION HANDLING ".center(58) + "#")
    print("#" * 60)
    print(f"\n  Provider: {PROVIDER} | Model: {MODEL}")
    print(f"  Update sessions: {len(sessions)}")
    print(f"  Contradictions to track: {len(CONTRADICTION_PROBES)}")

    # Initialize (connect to existing Phase 1 data)
    print("\n  Connecting to Graphiti...")
    graphiti = await create_graphiti()
    graphiti.llm_client.token_tracker.reset()

    print("  Connecting to Mem0...")
    mem0 = create_mem0()
    mem0_tracker = Mem0TokenTracker()
    mem0_tracker.patch(mem0)

    # ── Pre-update probes ──
    print("\n" + "=" * 60)
    print("  PRE-UPDATE PROBES")
    print("=" * 60)
    pre_results = await run_probes(graphiti, mem0, "Searching before ingesting updates...")

    # ── Ingest updates ──
    print("\n" + "=" * 60)
    print("  INGESTING UPDATES")
    print("=" * 60)
    await ingest_graphiti(graphiti, sessions)
    ingest_mem0(mem0, sessions)

    # ── Post-update probes ──
    print("\n" + "=" * 60)
    print("  POST-UPDATE PROBES")
    print("=" * 60)
    post_results = await run_probes(graphiti, mem0, "Searching after ingesting updates...")

    # ── LLM Assessment ──
    print("\n" + "=" * 60)
    print("  LLM ASSESSMENT: Contradiction Handling")
    print("=" * 60)

    contradiction_results = []
    for i, probe in enumerate(CONTRADICTION_PROBES):
        contradiction_results.append({
            "label": probe["label"],
            "original": probe["original"],
            "updated": probe["updated"],
            "type": probe["type"],
            "graphiti_pre": pre_results[i]["graphiti_formatted"],
            "mem0_pre": pre_results[i]["mem0_formatted"],
            "graphiti_post": post_results[i]["graphiti_formatted"],
            "mem0_post": post_results[i]["mem0_formatted"],
        })

    prompt = build_phase2_assessment_prompt(contradiction_results)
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
    print("\n  Phase 2 complete.\n")


if __name__ == "__main__":
    asyncio.run(main())
