"""LLM-based assessment utilities for comparing Graphiti vs Mem0 results."""

import os

from dotenv import load_dotenv

load_dotenv()

_ASSESSMENT_MODEL = "gemini-3-flash-preview"


def assess(prompt: str) -> str:
    """Call Gemini Flash to assess comparison results (always Gemini, regardless of benchmark provider)."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
    response = client.models.generate_content(
        model=_ASSESSMENT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.3,
            max_output_tokens=2000,
        ),
    )
    if response.candidates and response.candidates[0].content.parts:
        return response.candidates[0].content.parts[0].text
    return "(assessment failed)"


def _get(obj, key, default=None):
    """Get attribute from Pydantic model or dict."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def format_graphiti_results(edges: list, nodes: list) -> str:
    """Format Graphiti search results (edges + nodes) as readable text."""
    lines = []
    if nodes:
        lines.append("  Entity summaries:")
        for n in nodes[:5]:
            name = _get(n, "name", "?")
            summary = _get(n, "summary", "")
            if summary:
                lines.append(f"    - {name}: {summary[:150]}")
    if edges:
        lines.append("  Facts (edges):")
        for e in edges[:7]:
            fact = _get(e, "fact", "")
            invalid = _get(e, "invalid_at")
            status = " [OUTDATED]" if invalid else ""
            lines.append(f"    - {fact[:150]}{status}")
    if not lines:
        lines.append("  (no results)")
    return "\n".join(lines)


def format_mem0_results(memories: list, relations: list) -> str:
    """Format Mem0 search results (vector + graph) as readable text."""
    lines = []
    if memories:
        lines.append("  Vector memories:")
        for m in memories[:7]:
            text = m.get("memory", "") if isinstance(m, dict) else str(m)
            lines.append(f"    - {text[:150]}")
    if relations:
        lines.append("  Graph relations:")
        for r in relations[:7]:
            if isinstance(r, dict):
                src = r.get("source", "?")
                rel = r.get("relationship", "?")
                dst = r.get("destination", r.get("target", "?"))
                lines.append(f"    - {src} -> {rel} -> {dst}")
            else:
                lines.append(f"    - {str(r)[:150]}")
    if not lines:
        lines.append("  (no results)")
    return "\n".join(lines)


def build_phase1_assessment_prompt(
    probe_results: list[dict],
    g_node_count: int, g_edge_count: int, g_invalid_count: int,
    m_memory_count: int, m_relation_count: int,
) -> str:
    """Build the Phase 1 knowledge coverage assessment prompt."""
    sections = []
    for pr in probe_results:
        sections.append(f"""
Query: "{pr['query']}" ({pr['label']})

GRAPHITI results:
{pr['graphiti_formatted']}

MEM0 results:
{pr['mem0_formatted']}
""")

    return f"""You are evaluating two memory systems for a personal AI companion.
Both systems ingested the exact same 4 conversations about a user named Demy:
1. An ASD Level 1 diagnosis and emotional processing
2. Workplace feedback from tech lead Marco about being "hard to read"
3. A blue belt promotion at Roots MMA with sensory details
4. Childhood memories with mother Elena and brother Rodrigo

SYSTEM A — Graphiti (aggregated knowledge graph):
- Architecture: Everything in one Neo4j graph. Entities have enriched summaries. Edges carry natural-language facts with temporal fields.
- Extracted: {g_node_count} entities, {g_edge_count} fact edges ({g_invalid_count} marked outdated)

SYSTEM B — Mem0 (split vector + graph):
- Architecture: Vector store holds atomic fact strings. Separate graph holds thin triples (entity → relationship_type → entity).
- Extracted: {m_memory_count} vector memories, {m_relation_count} graph relations

Below are search results from both systems for {len(probe_results)} knowledge queries:
{"".join(sections)}

ASSESSMENT INSTRUCTIONS:
For each query, briefly note which system returned more useful context and why.

Then provide an overall comparison covering:
- Fact completeness: Did it capture the key facts from all 4 conversations?
- Entity relationships: Are connections between people/events preserved?
- Specificity: Are facts detailed or vague?
- Retrievability: Did the right information come back for each query?

### System Scores
End with a scores table in exactly this format (scores 1-5, 5 = best):

| Dimension          | Graphiti | Mem0 |
|--------------------|----------|------|
| Fact completeness  |          |      |
| Entity relations   |          |      |
| Specificity        |          |      |
| Retrievability     |          |      |
| **Overall**        |          |      |

### Verdict
For a personal companion that needs rich context about the user's life, which architecture provides better knowledge coverage and why? (2-3 sentences)"""


def build_phase2_assessment_prompt(contradiction_results: list[dict]) -> str:
    """Build the Phase 2 contradiction handling assessment prompt."""
    sections = []
    for cr in contradiction_results:
        sections.append(f"""
--- {cr['label']} ---
Original fact: {cr['original']}
Updated fact: {cr['updated']}
Type: {cr['type']}

BEFORE update:
  Graphiti: {cr['graphiti_pre']}
  Mem0: {cr['mem0_pre']}

AFTER update:
  Graphiti: {cr['graphiti_post']}
  Mem0: {cr['mem0_post']}
""")

    return f"""You are evaluating how two memory systems handle contradictions and updates for a personal AI companion.

The user's life facts changed between two time periods. Here are the changes and what each system returned before and after ingesting the updates:
{"".join(sections)}

SYSTEM A — Graphiti: Uses temporal invalidation (marks old facts with invalid_at timestamp, creates new facts).
SYSTEM B — Mem0: Uses LLM-driven UPDATE/DELETE on vector memories + graph relation updates.

ASSESSMENT INSTRUCTIONS:
For each changed fact, assess:
- Did the system correctly reflect the new information after the update?
- Is outdated information still returned as if current?
- Does the system distinguish between current and historical facts?

Assess each dimension:
- Temporal/update handling: Does it know what's current vs outdated?
- Retrievability of current facts: Can you get the right answer now?
- Additive fact handling: Was the new pet (Pixel) properly added?
- Historical awareness: Can it still reference old facts as past context?

### System Scores
End with a scores table in exactly this format (scores 1-5, 5 = best):

| Dimension              | Graphiti | Mem0 |
|------------------------|----------|------|
| Temporal handling       |          |      |
| Current fact retrieval  |          |      |
| Additive facts          |          |      |
| Historical awareness    |          |      |
| **Overall**             |          |      |

### Verdict
Which system would a companion trust more to give accurate, up-to-date answers about the user's current life? (2-3 sentences)"""


def build_phase3_assessment_prompt(query_results: list[dict], g_story_count: int, m_story_count: int) -> str:
    """Build the Phase 3 narrative retention assessment prompt."""
    sections = []
    for qr in query_results:
        sections.append(f"""
Query: "{qr['query']}" ({qr['label']})
Expected: {qr['expected']}

GRAPHITI results:
{qr['graphiti_formatted']}

MEM0 results:
{qr['mem0_formatted']}
""")

    return f"""You are evaluating how two memory systems retain a complex personal narrative for a personal AI companion.

The user told a detailed story they call "the forest event" — a traumatic childhood camping trip involving:
- Family camping at Parque Nacional de los Arrayanes (user age 7, with parents Tomás and Elena, brother Rodrigo)
- Sensory overload at a group campfire (noise, smoke, flickering light)
- Going nonverbal and walking into the forest to a mossy clearing
- Mother Elena finding them, panicking, shaking them, screaming
- Father Tomás trying to intervene, massive fight between parents
- Parents separating the following year (user carried guilt for 20 years believing they caused the divorce)
- Three lasting sensory triggers: wood smoke, running water, someone screaming a name
- Recent park incident: heard someone yell "SOFIA!", froze for 5 minutes (with cat Pixel)
- Currently planning EMDR therapy with Dr. Vega to process the trauma

SYSTEM A — Graphiti extracted {g_story_count} story-related facts into its knowledge graph.
SYSTEM B — Mem0 extracted {m_story_count} story-related vector memories.

Below are retrieval results for {len(query_results)} queries designed to test narrative retention:
{"".join(sections)}

ASSESSMENT INSTRUCTIONS:
For each query, note which system returned more relevant and connected information.

Assess each dimension:
- Fact completeness: How many story details were captured?
- Entity relationships: Are family members, therapist, locations connected?
- Narrative coherence: Can the story's sequence be reconstructed from the results?
- Named reference retrieval: Does searching "the forest event" retrieve the story?
- Causal chain preservation: Are cause-effect links maintained (overload → wandered off → found → fight → separation → guilt)?

### System Scores
End with a scores table in exactly this format (scores 1-5, 5 = best):

| Dimension                | Graphiti | Mem0 |
|--------------------------|----------|------|
| Fact completeness        |          |      |
| Entity relationships     |          |      |
| Narrative coherence      |          |      |
| Named reference retrieval|          |      |
| Causal chain preservation|          |      |
| **Overall**              |          |      |

### Verdict
For a personal companion that needs to understand and reference the user's life stories to provide meaningful support, which architecture is more capable and why? (2-3 sentences)"""
