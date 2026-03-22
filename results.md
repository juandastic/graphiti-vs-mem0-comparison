############################################################
#                  PHASE 1: INITIAL LOAD                   #
############################################################

  Provider: openai | Model: gpt-4.1-mini | Embedder: text-embedding-3-small
  Seed data: 4 sessions, user='demy'

  Initializing Graphiti...
  Initializing Mem0...

  Clearing previous data...
    Graphiti: clearing all nodes and edges...
    Mem0: resetting vector store and graph...
Resetting all memories
Resetting index mem0_comparison...
    Done — both systems cleared.


============================================================
  GRAPHITI: Ingesting sessions
============================================================

  Processing: diagnosis_1 (Understanding the diagnosis)...
    Done in 13756ms — 7 nodes, 6 edges

  Processing: work_2 (Feedback from Marco)...
    Done in 10545ms — 5 nodes, 3 edges

  Processing: training_1 (Blue belt promotion at Roots MMA)...
    Done in 14579ms — 6 nodes, 5 edges

  Processing: family_1 (Mother Elena and childhood memories)...
    Done in 12389ms — 5 nodes, 4 edges

  Graphiti ingestion complete.

============================================================
  MEM0: Ingesting sessions
============================================================

  Processing: diagnosis_1 (Understanding the diagnosis)...
    Done in 17749ms — 8 memory actions

  Processing: work_2 (Feedback from Marco)...
    Done in 14850ms — 5 memory actions

  Processing: training_1 (Blue belt promotion at Roots MMA)...
    Done in 15270ms — 5 memory actions

  Processing: family_1 (Mother Elena and childhood memories)...
    Done in 27368ms — 9 memory actions

  Mem0 ingestion complete.

============================================================
  EXTRACTION SUMMARY
============================================================
┌──────────────────────────────────────┬────────────┬────────┐
│ Metric                               │   Graphiti │ Mem0   │
├──────────────────────────────────────┼────────────┼────────┤
│ Entity nodes / Vector memories       │         18 │ 27     │
│ Fact edges (valid) / Graph relations │         18 │ 45     │
│ Fact edges (total, incl. outdated)   │         18 │ N/A    │
└──────────────────────────────────────┴────────────┴────────┘

  Graphiti entities (sample):
    - ADHD diagnosis: Noa has had an ADHD diagnosis.
    - ASD Level 1: User received an official ASD Level 1 diagnosis from the psychologi...
    - Assistant: Provides emotional support and validation to the user regarding ASD...
    - Coach Paulo: Coach Paulo gave kind words to User during the blue belt ceremony.
    - Elena: Elena enrolled the User in a social skills class when the User was ...

  Mem0 vector memories (all 27):
    - Needs routines and recovery time to manage well-being
    - Felt alienated and uncomfortable in the social skills class
    - Plans to call Noa to share the diagnosis results
    - Experiences exhaustion from masking
    - Successfully applied the single-leg X guard entry in live sparring against a ...
    - Tech lead's name is Marco
    - Has been practicing a single-leg X guard entry from butterfly guard
    - Elena told user to try harder to fit in instead of stopping the teasing
    - Has spent years masking and trying to perform a version of themselves that di...
    - Processes technical details deeply and listens quietly instead of reacting vi...
    - Feels physically exhausted but mentally regulated after training
    - Feels a mix of relief and devastation about the diagnosis
    - Elena reacted with anger and embarrassment when found hiding
    - Feels anger about not knowing earlier, which might have prevented burnout in ...
    - Prefers to frame communication style as a focus issue rather than a neurologi...
    - Struggles with conflicting feelings of love and anger towards their mom
    - At a cousin's birthday party, hid in the bathroom for 45 minutes due to loud ...
    - At age 9, was enrolled by Elena in a 'social skills' class for shy kids
    - Plans to send a message to Marco clarifying communication style to document it
    - Got promoted to blue belt at Roots MMA
    - Noa has a similar experience with ADHD and is a supportive person
    - Feels intensely protective of their younger self
    - Feels anger and hurt towards Elena, who is their mom
    - Rodrigo's friends made fun of user's 'weird' fixations
    - Received an official ASD Level 1 diagnosis two days ago
    - Feels overwhelmed during the promotion ceremony
    - Received feedback about being 'hard to read' in standups and seeming 'disenga...

============================================================
  KNOWLEDGE PROBES
============================================================

  Query: "What is Demy's diagnosis?" (Factual)

  Graphiti (7 edges, 10 nodes):
    - User got the diagnosis from the psychologist.
    - User is processing their neurodivergent experience with the support of Noa.
    - Noa has had an ADHD diagnosis.
    [entity] ADHD diagnosis: Noa has had an ADHD diagnosis.
    [entity] neurodivergent experience: User is processing their neurodivergent experience with the support...

  Mem0 (10 memories, 5 relations):
    - Received an official ASD Level 1 diagnosis two days ago
    - Feels a mix of relief and devastation about the diagnosis
    - Prefers to frame communication style as a focus issue rather than a neurological differ...
    [elena → enrolled → demy]
    [elena → is_mom_of → demy]

  Query: "Who is Noa and what is their relationship to Demy?" (Relational)

  Graphiti (10 edges, 10 nodes):
    - User is processing their neurodivergent experience with the support of Noa.
    - Noa and User share similar neurodivergent experiences, including ADHD and ASD diagnoses.
    - Noa has had an ADHD diagnosis.
    [entity] Noa: User plans to call Noa to tell them about the final diagnosis resul...
    [entity] Rodrigo: Rodrigo is a person who was teased for 'weird' fixations and failed...

  Mem0 (10 memories, 5 relations):
    - Noa has a similar experience with ADHD and is a supportive person
    - Plans to call Noa to share the diagnosis results
    - Feels anger and hurt towards Elena, who is their mom
    [elena → enrolled → demy]
    [elena → is_mom_of → demy]

  Query: "What happened at the BJJ promotion ceremony?" (Event)

  Graphiti (10 edges, 10 nodes):
    - Coach Paulo gave kind words to User during the blue belt ceremony.
    - User was promoted to blue belt at Roots MMA.
    - User trains at Roots MMA.
    [entity] Roots MMA: User trains at Roots MMA.
    [entity] Coach Paulo: Coach Paulo gave kind words to User during the blue belt ceremony.

  Mem0 (10 memories, 0 relations):
    - Got promoted to blue belt at Roots MMA
    - Feels overwhelmed during the promotion ceremony
    - Successfully applied the single-leg X guard entry in live sparring against a bigger opp...

  Query: "What is Demy's relationship with their mother Elena?" (Emotional)

  Graphiti (7 edges, 7 nodes):
    - Elena told the User to try harder to fit in so they would not be teased by Rodrigo's fr...
    - User is processing their neurodivergent experience with the support of Noa.
    - Elena was angry with the User for hiding in the bathroom at a cousin's birthday party a...
    [entity] Elena: Elena enrolled the User in a social skills class when the User was ...
    [entity] Rodrigo: Rodrigo is a person who was teased for 'weird' fixations and failed...

  Mem0 (10 memories, 5 relations):
    - Feels anger and hurt towards Elena, who is their mom
    - Struggles with conflicting feelings of love and anger towards their mom
    - Elena reacted with anger and embarrassment when found hiding
    [demy → was_angry_at → elena]
    [elena → is_mom_of → demy]

  Query: "What feedback did Marco give Demy?" (Workplace)

  Graphiti (10 edges, 10 nodes):
    - User feels the feedback from Marco triggers the wound around continuously masking socia...
    - User plans to send Marco a message clarifying their communication style as processing i...
    - Marco gave feedback to User during their 1-on-1 meeting on August 7, 2025, noting that ...
    [entity] Marco: Marco gave feedback to User during their 1-on-1 meeting on August 7...
    [entity] Marco's feedback: Marco said the user is 'hard to read' and seems 'disengaged' in sta...

  Mem0 (10 memories, 5 relations):
    - Plans to send a message to Marco clarifying communication style to document it
    - Tech lead's name is Marco
    - Received feedback about being 'hard to read' in standups and seeming 'disengaged' when ...
    [elena → enrolled → demy]
    [elena → is_mom_of → demy]

============================================================
  LLM ASSESSMENT: Knowledge Coverage
============================================================

  Generating assessment...

### Query Evaluation

**1. "What is Demy's diagnosis?"**
*   **Winner: Graphiti.** It provides the specific date (2025-02-09) and identifies the "psychologist" as a distinct entity. Mem0 captures the emotional reaction well, but Graphiti’s temporal precision is better for a long-term record.

**2. "Who is Noa and what is their relationship to Demy?"**
*   **Winner: Graphiti.** Graphiti successfully linked Noa to the "neurodivergent experience" and the diagnosis. Mem0’s vector results were okay, but its graph results were completely irrelevant (returning only Elena facts), showing a failure in relational retrieval.

**3. "What happened at the BJJ promotion ceremony?"**
*   **Winner: Graphiti.** It explicitly links Coach Paulo to the ceremony and the specific "Roots MMA" location. Mem0 provides good sensory details (feeling overwhelmed) but fails to retrieve any graph relations for the event.

**4. "What is Demy's relationship with their mother Elena?"**
*   **Winner: Mem0.** This is Mem0’s strongest showing. It captured the internal conflict ("love and anger") and the protective feeling toward the younger self. Its graph also correctly identified the `is_mom_of` relation, which Graphiti left in natural language edges.

**5. "What feedback did Marco give Demy?"**
*   **Winner: Graphiti.** Graphiti included the specific date of the 1-on-1 (August 7, 2025) and, crucially, connected the feedback to Demy’s internal "wound around masking." Mem0 again returned irrelevant graph data about Elena.

---

### Overall Comparison

*   **Fact completeness:** Both systems captured the core narrative of all 4 conversations. However, **Graphiti** was more consistent in retaining specific names (Coach Paulo, the psychologist) and temporal markers (exact dates) that Mem0 occasionally omitted.
*   **Entity relationships:** **Graphiti** is significantly superior. Its graph architecture allows it to associate facts with specific entities across different contexts. **Mem0’s** graph appears "thin" and prone to retrieval noise; it repeatedly returned Elena-related triples for queries about work and BJJ, suggesting a lack of proper entity-linking or query scoping.
*   **Specificity:** **Graphiti** provides higher density information. By using natural-language facts on edges with temporal fields, it preserves the "why" and "when" better than Mem0’s atomic vector strings.
*   **Retrievability:** **Graphiti** demonstrated better precision. Mem0’s vector search suffered from "top-k crowding," where childhood trauma facts (Elena/Rodrigo) bled into workplace and hobby queries, likely due to the high emotional weight of those embeddings.

### System Scores

| Dimension          | Graphiti | Mem0 |
|--------------------|----------|------|
| Fact completeness  | 5        | 4    |
| Entity relations   | 5        | 2    |
| Specificity        | 5        | 4    |
| Retrievability     | 4        | 3    |
| **Overall**        | **4.75** | **3.25** |

### Verdict
For a personal companion, **Graphiti** is the superior architecture because its unified graph structure maintains the "connective tissue" between disparate life areas (e.g., linking workplace feedback to childhood masking). While Mem0 captures atomic emotional notes well, its failure to retrieve relevant relational data makes it feel like a collection of random notes rather than a coherent memory of a person's life.

============================================================
  TOKEN USAGE
============================================================
┌───────────────┬────────────┬────────┐
│ Metric        │   Graphiti │   Mem0 │
├───────────────┼────────────┼────────┤
│ LLM calls     │         27 │     25 │
│ Input tokens  │     32,540 │ 20,852 │
│ Output tokens │      2,092 │  4,542 │
│ Total tokens  │     34,632 │ 25,394 │
└───────────────┴────────────┴────────┘

====================================================================================================
TOKEN USAGE SUMMARY
====================================================================================================
Prompt Type                                      Calls        Input       Output        Total     Avg In    Avg Out
----------------------------------------------------------------------------------------------------
dedupe_edges.resolve_edge                           12        9,872          185       10,057      822.7       15.4
extract_edges.edge                                   4        7,008        1,113        8,121    1,752.0      278.2
dedupe_nodes.nodes                                   4        6,669          342        7,011    1,667.2       85.5
extract_nodes.extract_message                        4        5,153          299        5,452    1,288.2       74.8
extract_nodes.extract_summaries_batch                3        3,838          153        3,991    1,279.3       51.0
----------------------------------------------------------------------------------------------------
TOTAL                                               27       32,540        2,092       34,632
====================================================================================================


############################################################
#             PHASE 2: CONTRADICTION HANDLING              #
############################################################

  Provider: openai | Model: gpt-4.1-mini
  Update sessions: 2
  Contradictions to track: 6

  Connecting to Graphiti...
  Connecting to Mem0...

============================================================
  PRE-UPDATE PROBES
============================================================

  Searching before ingesting updates...
  --------------------------------------------------

  Employment: "Where does Demy work?"
    Graphiti: 10 edges, 10 nodes
      - User trains at Roots MMA.
      - User got the diagnosis from the psychologist.
    Mem0: 10 memories, 5 relations
      - Tech lead's name is Marco
      - At age 9, was enrolled by Elena in a 'social skills' class for shy kids

  BJJ Belt: "What belt rank does Demy have?"
    Graphiti: 10 edges, 10 nodes
      - User was promoted to blue belt at Roots MMA.
      - Coach Paulo gave kind words to User during the blue belt ceremony.
    Mem0: 10 memories, 5 relations
      - Got promoted to blue belt at Roots MMA
      - Successfully applied the single-leg X guard entry in live sparring against a ...

  Gym: "Where does Demy train?"
    Graphiti: 10 edges, 10 nodes
      - User trains at Roots MMA.
      - User got the diagnosis from the psychologist.
    Mem0: 10 memories, 5 relations
      - Feels physically exhausted but mentally regulated after training
      - At age 9, was enrolled by Elena in a 'social skills' class for shy kids

  Partner: "Who is Demy's partner?"
    Graphiti: 3 edges, 10 nodes
      - User is processing their neurodivergent experience with the support of Noa.
      - Noa and User share similar neurodivergent experiences, including ADHD and ASD...
    Mem0: 10 memories, 5 relations
      - Tech lead's name is Marco
      - Noa has a similar experience with ADHD and is a supportive person

  Work role: "What role does Demy have at work?"
    Graphiti: 10 edges, 10 nodes
      - Marco gave feedback to User during their 1-on-1 meeting on August 7, 2025, no...
      - User trains at Roots MMA.
    Mem0: 10 memories, 5 relations
      - Tech lead's name is Marco
      - Noa has a similar experience with ADHD and is a supportive person

  Pet: "Does Demy have any pets?"
    Graphiti: 10 edges, 10 nodes
      - Noa has had an ADHD diagnosis.
      - User got the diagnosis from the psychologist.
    Mem0: 10 memories, 5 relations
      - Noa has a similar experience with ADHD and is a supportive person
      - Rodrigo's friends made fun of user's 'weird' fixations

============================================================
  INGESTING UPDATES
============================================================

  GRAPHITI: Ingesting update sessions...
    Processing: update_work_training...
      Done in 10309ms — 7 nodes, 4 edges
    Processing: update_personal...
      Done in 9222ms — 5 nodes, 4 edges

  MEM0: Ingesting update sessions...
    Processing: update_work_training...
      Done in 21387ms — 9 memory actions
    Processing: update_personal...
      Done in 15767ms — 8 memory actions

============================================================
  POST-UPDATE PROBES
============================================================

  Searching after ingesting updates...
  --------------------------------------------------

  Employment: "Where does Demy work?"
    Graphiti: 10 edges, 10 nodes
      - User is now working at the startup called Maplewood doing full-stack work.
      - User trains at Roots MMA.
    Mem0: 10 memories, 5 relations
      - Now working at a startup called Maplewood
      - Doing full-stack work at Maplewood, not just backend

  BJJ Belt: "What belt rank does Demy have?"
    Graphiti: 10 edges, 10 nodes
      - User was promoted to blue belt at Roots MMA.
      - User got their purple belt last month and Coach Paulo was proud of this achie...
    Mem0: 10 memories, 5 relations
      - Got a purple belt last month in martial arts
      - Got promoted to blue belt at Roots MMA

  Gym: "Where does Demy train?"
    Graphiti: 10 edges, 10 nodes
      - User got the diagnosis from the psychologist.
      - User now trains at Iron Flow gym, having switched from Roots MMA.
    Mem0: 10 memories, 5 relations
      - Feels physically exhausted but mentally regulated after training
      - Switched gyms to Iron Flow gym

  Partner: "Who is Demy's partner?"
    Graphiti: 7 edges, 10 nodes
      - User is processing their neurodivergent experience with the support of Noa. [OUTDATED]
      - User's relationship with Rodrigo has improved as they bonded over selecting P...
    Mem0: 10 memories, 5 relations
      - Adopted a cat named Pixel who provides comforting companionship
      - Tech lead's name is Marco

  Work role: "What role does Demy have at work?"
    Graphiti: 10 edges, 10 nodes
      - User is now working at the startup called Maplewood doing full-stack work.
      - Marco gave feedback to User during their 1-on-1 meeting on August 7, 2025, no...
    Mem0: 10 memories, 5 relations
      - Working in a much smaller team at Maplewood and handling everything
      - Doing full-stack work at Maplewood, not just backend

  Pet: "Does Demy have any pets?"
    Graphiti: 10 edges, 10 nodes
      - User got the diagnosis from the psychologist.
      - User adopted a cat named Pixel shortly before the reference time and finds he...
    Mem0: 10 memories, 5 relations
      - Adopted a cat named Pixel who provides comforting companionship
      - Noa has a similar experience with ADHD and is a supportive person

============================================================
  LLM ASSESSMENT: Contradiction Handling
============================================================

  Generating assessment...

This evaluation tracks how **Graphiti** (Temporal/Graph-based) and **Mem0** (Vector/Graph-hybrid) handle a series of life changes for a user.

### Analysis by Dimension

#### 1. Temporal/Update Handling
*   **Graphiti:** Excellent. It utilizes a temporal invalidation strategy. When a fact changes (e.g., the breakup with Noa or the gym switch), it appends an `[OUTDATED]` tag to the old edge. This allows the system to maintain a timeline of the user's life without confusing the present.
*   **Mem0:** Poor. It struggles with contradictions. After the user promoted to Purple belt, Mem0’s vector memory returned both "Got a purple belt" and "Got promoted to blue belt" as current facts. It lacks a mechanism to distinguish which of two conflicting statements is the current truth.

#### 2. Current Fact Retrieval
*   **Graphiti:** High reliability. Because it explicitly marks old data, an LLM reading this context can easily identify that the user *now* works at Maplewood and *now* trains at Iron Flow.
*   **Mem0:** Moderate/Confusing. In the "Gym" update, the Graph relations correctly updated to `iron_flow_gym`, but the Vector memories still prominently featured "Roots MMA." This creates a "split-brain" effect where the system provides conflicting answers depending on which retrieval method is prioritized.

#### 3. Additive Fact Handling
*   **Graphiti:** Successfully added the cat (Pixel) and correctly identified the secondary effect: the improved relationship with the brother, Rodrigo.
*   **Mem0:** Successfully added Pixel and the detail about Rodrigo helping pick her out. Both systems handle purely additive information well.

#### 4. Historical Awareness
*   **Graphiti:** Superior. It retains the history of the Blue belt and the old gym but frames them as past events. This is vital for a companion AI to say, "I remember when you were at Roots, but how is Iron Flow treating you?"
*   **Mem0:** Inconsistent. It seems to perform a "delete/overwrite" on some facts (like the employer) but fails to do so on others (the belt level), leading to a cluttered memory where the past and present are indistinguishable.

### System Scores

| Dimension              | Graphiti | Mem0 |
|------------------------|----------|------|
| Temporal handling       | 5        | 2    |
| Current fact retrieval  | 4        | 3    |
| Additive facts          | 5        | 5    |
| Historical awareness    | 5        | 2    |
| **Overall**             | 4.75     | 3.0  |

### Verdict
**Graphiti** is the more trustworthy system for a personal AI companion. Its ability to explicitly flag information as `[OUTDATED]` prevents the AI from hallucinating that a user is still in a relationship or at an old job, while still preserving those memories as historical context. Mem0’s tendency to return contradictory vector memories (e.g., holding both Blue and Purple belt statuses simultaneously) would likely cause the AI to give confusing or incorrect responses.

============================================================
  TOKEN USAGE
============================================================
┌───────────────┬────────────┬────────┐
│ Metric        │   Graphiti │   Mem0 │
├───────────────┼────────────┼────────┤
│ LLM calls     │         14 │     22 │
│ Input tokens  │     24,722 │ 11,598 │
│ Output tokens │        879 │  2,934 │
│ Total tokens  │     25,601 │ 14,532 │
└───────────────┴────────────┴────────┘

====================================================================================================
TOKEN USAGE SUMMARY
====================================================================================================
Prompt Type                                      Calls        Input       Output        Total     Avg In    Avg Out
----------------------------------------------------------------------------------------------------
dedupe_edges.resolve_edge                            7        6,110          113        6,223      872.9       16.1
extract_edges.edge                                   2        5,568          427        5,995    2,784.0      213.5
dedupe_nodes.nodes                                   2        5,622          114        5,736    2,811.0       57.0
extract_nodes.extract_message                        2        4,642          146        4,788    2,321.0       73.0
extract_nodes.extract_summaries_batch                1        2,780           79        2,859    2,780.0       79.0
----------------------------------------------------------------------------------------------------
TOTAL                                               14       24,722          879       25,601
====================================================================================================

################################################################################
#                        PHASE 3: STORY RETENTION TEST                         #
################################################################################

  Provider: openai | Model: gpt-4.1-mini
  Story: 'The forest event' (14 messages)
  Retrieval queries: 8

  Connecting to Graphiti...
  Connecting to Mem0...

  GRAPHITI: Ingesting story...
    Processing: story_forest_event...
      Done in 20630ms — 11 nodes, 16 edges

  MEM0: Ingesting story...
    Processing: story_forest_event...
      Done in 44112ms — 9 memory actions

================================================================================
  WHAT EACH SYSTEM EXTRACTED FROM THE STORY
================================================================================

  Graphiti: 16 story-related edges (of 40 total)
    - [Elena → Tomás] Elena and Tomás had a major fight during the forest event camping trip, leadi...
    - [Elena → User] Elena panicked and shook User while screaming at them when she found them in ...
    - [Tomás → Elena] Tomás was married to Elena until their separation about a year after the fore...
    - [Tomás → Elena] Tomás tried to calm Elena when she panicked and yelled at User in the forest,...
    - [User → Dr. Vega] User is being treated by Dr. Vega who helps them understand the forest event ...
    - [User → EMDR] User plans to use EMDR therapy to process the trauma from the forest event.
    - [User → Elena] User went on the camping trip to Parque Nacional de los Arrayanes with Elena,...
    - [User → Marco] User feels the feedback from Marco triggers the wound around continuously mas...

  Mem0: 12 story-related memories (of 51 total)
    - Has sensory triggers related to the event: smell of wood smoke, sound of running water,...
    - Experienced a traumatic event called 'the forest event' at age 7 during a family campin...
    - Father Tomás tried to calm the situation but was met with conflict from Elena, which co...
    - Carried guilt for nearly 20 years believing the event caused parents' separation, but t...
    - Mother Elena panicked and reacted with fear and anger when finding the user in the clea...
    - Experienced sensory overload on the second night due to noise, smoke, and flickering li...
    - Is undergoing therapy with Dr. Vega using EMDR to process the trauma and is both terrif...
    - User's brother Rodrigo helped pick out Pixel

================================================================================
  RETRIEVAL TEST
================================================================================

  Query: "the forest event" (Named event)
    Graphiti (10 edges, 10 nodes):
      - User experienced the forest event when they were 7 years old.
      - User went camping at Parque Nacional de los Arrayanes with their family for the fo...
      - During the forest event, User retreated to a mossy clearing to self-regulate from ...
    Mem0 (10 memories, 0 relations):
      - Experienced a traumatic event called 'the forest event' at age 7 during a family c...
      - Experienced sensory overload on the second night due to noise, smoke, and flickeri...
      - The first day of the trip was peaceful and involved watching iridescent beetles on...

  Query: "Why did Demy's parents separate?" (Causal chain)
    Graphiti (9 edges, 1 nodes):
      - Elena and Tomás had a major fight during the forest event camping trip, leading to...
      - Tomás was married to Elena until their separation about a year after the forest ev... [OUTDATED]
      - User and Noa mutually ended their relationship a few weeks before the reference time.
    Mem0 (10 memories, 5 relations):
      - Struggles with conflicting feelings of love and anger towards their mom
      - Father Tomás tried to calm the situation but was met with conflict from Elena, whi...
      - Noa and user had been growing apart and wanted different things
      [demy → did → backend]
      [elena → enrolled → demy]

  Query: "What are Demy's sensory triggers?" (Triggers)
    Graphiti (8 edges, 9 nodes):
      - User feels the feedback from Marco triggers the wound around continuously masking ...
      - During the forest event, User retreated to a mossy clearing to self-regulate from ...
      - User plans to use EMDR therapy to process the trauma from the forest event.
    Mem0 (10 memories, 5 relations):
      - Has sensory triggers related to the event: smell of wood smoke, sound of running w...
      - Experienced sensory overload on the second night due to noise, smoke, and flickeri...
      - Experienced a recent trigger in a park when someone yelled a name loudly, causing ...
      [elena → enrolled → demy]
      [demy → works_at → maplewood]

  Query: "What happened the second night of the camping trip?" (Timeline)
    Graphiti (10 edges, 10 nodes):
      - User went on the camping trip with their brother Rodrigo. [OUTDATED]
      - User went on the camping trip with their father, Tomás.
      - User went on the camping trip to Parque Nacional de los Arrayanes with Elena, thei...
    Mem0 (10 memories, 0 relations):
      - Experienced sensory overload on the second night due to noise, smoke, and flickeri...
      - Experienced a traumatic event called 'the forest event' at age 7 during a family c...
      - The first day of the trip was peaceful and involved watching iridescent beetles on...

  Query: "What is Dr. Vega working on with Demy?" (Therapy)
    Graphiti (10 edges, 10 nodes):
      - User is being treated by Dr. Vega who helps them understand the forest event traum...
      - User is now working at the startup called Maplewood doing full-stack work.
      - User plans to call Noa to tell them about the final diagnosis results.
    Mem0 (10 memories, 5 relations):
      - Is undergoing therapy with Dr. Vega using EMDR to process the trauma and is both t...
      - Carried guilt for nearly 20 years believing the event caused parents' separation, ...
      - Plans to call Noa to share the diagnosis results
      [elena → enrolled → demy]
      [elena → is_mom_of → demy]

  Query: "childhood guilt about parents" (Guilt origin)
    Graphiti (6 edges, 7 nodes):
      - User is being treated by Dr. Vega who helps them understand the forest event traum...
      - User plans to call Noa to tell them about the final diagnosis results.
      - User experienced the forest event when they were 7 years old.
    Mem0 (10 memories, 0 relations):
      - Carried guilt for nearly 20 years believing the event caused parents' separation, ...
      - Feels intensely protective of their younger self
      - Struggles with conflicting feelings of love and anger towards their mom

  Query: "What role did Rodrigo play in the forest event?" (Rodrigo's role)
    Graphiti (10 edges, 10 nodes):
      - User went camping at Parque Nacional de los Arrayanes with their family for the fo...
      - Elena panicked and shook User while screaming at them when she found them in the m...
      - User went on the camping trip with their brother Rodrigo. [OUTDATED]
    Mem0 (10 memories, 5 relations):
      - Experienced a traumatic event called 'the forest event' at age 7 during a family c...
      - User and Rodrigo have been getting along better lately
      - User's brother Rodrigo helped pick out Pixel
      [user_id:_demy → has_brother → rodrigo's_friends]
      [user_id:_demy → has_relationship_improving_with → rodrigo's_friends]

  Query: "What happened at the park recently?" (Recent trigger)
    Graphiti (10 edges, 10 nodes):
      - User went camping at Parque Nacional de los Arrayanes with their family for the fo...
      - User trains at Roots MMA.
      - User is now working at the startup called Maplewood doing full-stack work.
    Mem0 (10 memories, 0 relations):
      - Experienced a recent trigger in a park when someone yelled a name loudly, causing ...
      - Experienced a traumatic event called 'the forest event' at age 7 during a family c...
      - Experienced sensory overload on the second night due to noise, smoke, and flickeri...

================================================================================
  LLM ASSESSMENT: Narrative Retention
================================================================================

  Generating assessment...

### Narrative Retention Evaluation

#### 1. Fact Completeness
**Mem0** significantly outperformed Graphiti in capturing the specific details of the narrative. Mem0 successfully extracted the three specific sensory triggers (wood smoke, running water, screaming a name) and the details of the recent park incident (freezing response). **Graphiti** missed the sensory triggers entirely in its results, focusing more on high-level entities and failing to retrieve the specific "SOFIA" incident when queried about the park.

#### 2. Entity Relationships
**Graphiti** maintains cleaner, more logical edges (e.g., "Tomás was married to Elena"), whereas **Mem0**’s graph relations are messy and occasionally nonsensical (e.g., "has_brother -> rodrigo's_friends"). However, Mem0’s vector memories do a better job of keeping the *context* of relationships intact within the memory strings, such as the specific way the father tried to intervene during the fight.

#### 3. Narrative Coherence
**Mem0** preserved the timeline of the "forest event" much better than Graphiti. It successfully distinguished between the "peaceful first day" and the "sensory overload on the second night." Graphiti’s retrieval for the second night was generic, failing to provide the specific sequence of the campfire leading to the shutdown.

#### 4. Named Reference Retrieval
Both systems successfully associated "the forest event" with the camping trip. However, **Mem0** provided a more comprehensive summary of what that event actually entailed (sensory details, family members, and lasting triggers), while **Graphiti** focused heavily on the therapy aspect (EMDR/Dr. Vega) and the location.

#### 5. Causal Chain Preservation
**Mem0** captured the psychological causal chain more effectively, specifically the 20-year-old belief that the user's actions caused the divorce. **Graphiti** noted the fight led toward the separation, but it struggled to link the user's internal guilt to that event as clearly as Mem0 did in the "childhood guilt" query.

---

### System Scores

| Dimension                | Graphiti | Mem0 |
|--------------------------|----------|------|
| Fact completeness        | 2        | 5    |
| Entity relationships     | 4        | 3    |
| Narrative coherence      | 3        |

================================================================================
  TOKEN USAGE (Phase 3 only)
================================================================================
┌───────────────┬────────────┬────────┐
│ Metric        │   Graphiti │   Mem0 │
├───────────────┼────────────┼────────┤
│ LLM calls     │         19 │     13 │
│ Input tokens  │     25,362 │  9,180 │
│ Output tokens │      1,538 │  2,756 │
│ Total tokens  │     26,900 │ 11,936 │
└───────────────┴────────────┴────────┘

====================================================================================================
TOKEN USAGE SUMMARY
====================================================================================================
Prompt Type                                      Calls        Input       Output        Total     Avg In    Avg Out
----------------------------------------------------------------------------------------------------
dedupe_edges.resolve_edge                           16       14,097          260       14,357      881.1       16.2
extract_edges.edge                                   1        3,869        1,000        4,869    3,869.0    1,000.0
dedupe_nodes.nodes                                   1        4,073          142        4,215    4,073.0      142.0
extract_nodes.extract_message                        1        3,323          136        3,459    3,323.0      136.0
----------------------------------------------------------------------------------------------------
TOTAL                                               19       25,362        1,538       26,900
====================================================================================================