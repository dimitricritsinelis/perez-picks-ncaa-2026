# Prompt 2 Builder: Bracket Decision Pass

## What This Is

This is a **prompt-building prompt**. Your job is to generate the final Prompt 2 that will be given to Claude Opus (extended thinking) in a fresh context window alongside the `prompt2_handoff.json` artifact.

## Context

- **Prompt 1** (Claude Code pipeline) extracted, normalized, and validated all tournament data from the 2026 NCAA Tournament PDF into a compact handoff artifact.
- **Prompt 2** (this output) runs in Claude Opus with extended thinking. It receives ONLY the handoff artifact and must produce a complete 63-game bracket.
- The handoff artifact is self-sufficient. Prompt 2 should NOT need any external data, the original PDF, or any knowledge of how Prompt 1 worked internally.

## Constraints on the Generated Prompt

### Token budget
- The handoff JSON for 68 teams at ~50-80 fields each will be roughly 30K-50K tokens.
- Claude Opus extended thinking has a 200K context window.
- The prompt itself should be **under 4K tokens**. The handoff artifact does the heavy lifting.
- Do NOT repeat the decision_config from the handoff in the prompt. Reference it: "Use the decision_config in the handoff."

### What the prompt must do
1. Accept `prompt2_handoff.json` as the sole data input
2. Check `readiness_status`. If NOT_READY, stop and explain why.
3. Fill all 63 games of the bracket (32 + 16 + 8 + 4 + 2 + 1)
4. Handle First Four: resolve play-in games first, then proceed with the main bracket
5. For each game, produce: winner, confidence level, and a 1-sentence rationale
6. Output a structured bracket object (JSON or clean table)

### What the prompt must NOT do
- Hallucinate stats not in the handoff
- Apply narrative-based reasoning ("they always choke in March")
- Force a fixed number of upsets
- Override the decision_config's tier weights without justification
- Use brand/prestige as a decision factor
- Predict scores or exact point margins

### Decision framework the prompt should enforce
The prompt should instruct Claude Opus to:

1. **Read the decision_config first.** Tier weights, round adjustments, champion viability rules, upset policy, probability mapping, and confidence mapping are all in the handoff. Use them.

2. **For each game, in order from Round of 64 through Championship:**
   - Look up both teams' handoff data
   - Compute a composite edge using tier-weighted fields
   - Apply round-specific adjustments (e.g., more matchup weight in R64, more baseline weight in E8+)
   - Map composite edge to win probability using the probability mapping
   - Select winner = team with higher composite score
   - Assign confidence: High / Medium / Low per the confidence mapping rules
   - Write 1-sentence rationale citing the primary differentiator

3. **For champion selection:**
   - Apply the champion viability filter from decision_config
   - Do not pick a champion that fails the viability filter unless no candidate passes
   - Strong preference for teams with high title_candidate_score, balance_score, and defense_strength

4. **For upset picks:**
   - Follow the upset policy from decision_config
   - Require a real composite case (not just one flashy Tier 3 metric)
   - Penalize upsets driven by volatile style factors alone

5. **For missing data:**
   - If a team has missing_critical_count >= threshold, apply confidence penalty
   - If both teams have significant gaps, note uncertainty and lean toward the higher seed

6. **For First Four games:**
   - Treat as regular games but note these teams enter the main bracket at lower data confidence
   - The winner inherits the bracket slot

### Output format the prompt should request

```json
{
  "bracket": {
    "first_four": [
      {"game": "Midwest_16", "team_a": "umbc", "team_b": "howard", "winner": "...", "confidence": "...", "rationale": "..."},
      ...
    ],
    "round_of_64": [
      {"game_id": "E_1v16", "region": "East", "higher_seed": "duke", "lower_seed": "siena", "winner": "...", "confidence": "...", "rationale": "..."},
      ...
    ],
    "round_of_32": [ ... ],
    "sweet_16": [ ... ],
    "elite_8": [ ... ],
    "final_four": [ ... ],
    "championship": { ... },
    "champion": "..."
  },
  "summary": {
    "total_upsets": <int>,
    "upset_list": [ {"round": "...", "winner": "...", "loser": "...", "seed_diff": <int>} ],
    "champion_rationale": "...",
    "final_four_teams": ["...", "...", "...", "..."],
    "confidence_distribution": {"high": <int>, "medium": <int>, "low": <int>},
    "data_quality_flags": ["teams with notable data gaps"]
  }
}
```

### Thinking instructions
Since this runs in extended thinking mode, the prompt should explicitly instruct:
- Use thinking to work through each game methodically
- Do NOT skip games or batch-decide entire regions at once
- Show your composite scoring work in thinking, but keep the final output clean
- If you notice a conflict between your intuition and the data, go with the data
- Flag any handoff data that seems inconsistent (e.g., high predictive consensus but low market support)

---

## Generate the Prompt

Using the above framework, generate a complete, ready-to-use Prompt 2. The output should be:

1. A system prompt (if applicable) or preamble
2. The user message that accompanies the handoff JSON
3. No placeholder text -- every instruction should be concrete

### Template for the generated prompt:

```
[SYSTEM / PREAMBLE]
You are a quantitative bracket analyst. You do not use narratives, brand prestige, or gut feelings. You use structured data, tier-weighted composite scoring, and calibrated probability estimates.

[USER MESSAGE]
I am providing you with `prompt2_handoff.json`, the complete decision-ready dataset for the 2026 NCAA Men's Basketball Tournament. This artifact was built by a separate data extraction pipeline and contains:

- Tournament metadata and readiness status
- Global priors (round adjustments, champion viability rules, upset policy, probability/confidence mapping)
- A full decision_config with tier weights and scoring rules
- Compact per-team data for all 68 tournament teams

Your job: fill the complete 63-game bracket.

**Step 0: Readiness check**
Read meta.readiness_status. If NOT_READY, stop and list blockers. If READY_WITH_WARNINGS, note warnings but proceed.

**Step 1: Read decision_config**
[... tier weights, round adjustments, champion viability, upset policy, probability mapping, confidence mapping -- all from the handoff. Do not invent your own framework.]

**Step 2: Resolve First Four**
[4 play-in games. Winners advance to main bracket slots.]

**Step 3: Fill bracket round by round**
For each game, Round of 64 through Championship:
- Look up both teams
- Compute tier-weighted composite edge
- Apply round-specific adjustments
- Map to win probability
- Pick winner, assign confidence, write 1-sentence rationale

**Step 4: Champion selection**
Apply champion viability filter. Select champion from viable candidates only.

**Step 5: Output**
Return the complete bracket as structured JSON with the schema specified below.

[... paste output schema ...]

**Rules:**
- Never hallucinate a stat. If a field is null, treat it as missing per the missing-data policy in decision_config.
- Never use brand prestige, historical narratives, or "they always choke" reasoning.
- Never force a fixed upset count. Every upset must have a composite case.
- In your thinking, work through each game explicitly. Do not batch-decide.
- If data conflicts with intuition, go with data.
- Keep rationales to 1 sentence citing the primary differentiator (e.g., "Duke's 37.3 adj_eff_margin and elite defense overwhelm Siena's limited profile").
```

### Adaptation notes
- If the handoff has `market_data_scope: "round1_lines_only_unless_external"`, the generated prompt should tell Claude Opus to weight market_power_score lower than default since it lacks futures data.
- If readiness_status is READY_WITH_WARNINGS, the prompt should instruct Claude Opus to list the warnings before proceeding.
- If external enrichment CSVs were provided (futures, injuries), the handoff will reflect richer market and availability data, and the prompt can weight those fields at default levels.

### Quality checks for the generated prompt
Before finalizing, verify:
- [ ] Prompt is under 4K tokens
- [ ] Does not repeat data already in the handoff
- [ ] References decision_config by name, does not re-specify weights
- [ ] Requests structured JSON output
- [ ] Includes explicit First Four handling
- [ ] Includes champion viability filter
- [ ] Includes upset policy reference
- [ ] Includes missing data handling
- [ ] Includes thinking instructions for extended thinking mode
- [ ] Does not contain any bracket picks or opinions
