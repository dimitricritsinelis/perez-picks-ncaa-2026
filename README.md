# 2026 NCAA Tournament Bracket Pipeline

## Architecture

```
┌─────────────────────────────────────────────────┐
│  PROMPT 1: Claude Code (Data Extraction)        │
│                                                 │
│  Input:  PDF + entity_map + config.yaml         │
│  Tool:   Claude Code Desktop                    │
│  Output: prompt2_handoff.json (+ audit files)   │
│                                                 │
│  9-stage pipeline:                              │
│  extract → normalize → enrich → engineer →      │
│  validate → build artifacts                     │
└──────────────────────┬──────────────────────────┘
                       │
                       │  prompt2_handoff.json
                       │  (self-sufficient, ~30-50K tokens)
                       ▼
┌─────────────────────────────────────────────────┐
│  PROMPT 2: Claude Opus (Extended Thinking)      │
│                                                 │
│  Input:  prompt2_handoff.json + bracket prompt  │
│  Tool:   Claude.ai (Opus, extended thinking)    │
│  Output: Complete 63-game bracket (JSON)        │
│                                                 │
│  Uses: decision_config from handoff, tier       │
│  weights, round adjustments, upset policy       │
└─────────────────────────────────────────────────┘
```

## Files in This Package

| File | Purpose |
|---|---|
| `CLAUDE.md` | Pipeline instructions for Claude Code. Place in project root. |
| `config.yaml` | Thresholds, tier weights, schema config. Referenced by scripts. |
| `entity_map.json` | Canonical team names, aliases, seeds, regions, bracket slots. Pre-built from PDF. |
| `prompt2_builder.md` | Prompt-building prompt. Use to generate the final Prompt 2 for Claude Opus. |
| `README.md` | This file. |

## Setup

### 1. Create project directory

```bash
mkdir -p ncaa-2026/{data/{raw/team_pages,external,output},scripts}
```

### 2. Copy files

```bash
cp CLAUDE.md config.yaml entity_map.json ncaa-2026/
cp 2026_NCAA_Tournament_Guide.pdf ncaa-2026/data/
```

### 3. (Optional) Add external data

If you have access to external sources, place CSVs in `ncaa-2026/data/external/`:

```
data/external/
├── torvik_ratings.csv      # Full T-Rank with efficiency values
├── market_futures.csv      # Title/F4/region odds
└── injuries.csv            # Confirmed out / questionable
```

Format: each CSV must include `team_name` (matching an alias in entity_map) plus `source_name`, `season_label`, `timestamp` columns.

### 4. Open in Claude Code Desktop

```bash
cd ncaa-2026
# Claude Code Desktop will read CLAUDE.md automatically
```

## Running the Pipeline

### Option A: Let Claude Code drive

Open Claude Code Desktop in the project directory. It will read `CLAUDE.md` and execute the 9-stage pipeline. You can prompt it with:

> "Run the full extraction pipeline per CLAUDE.md. Start with Stage 1."

Or run stage-by-stage for better QA:

> "Run Stage 1: extract bracket structure from the PDF."

Then after verifying output:

> "Run Stage 2: extract advanced rankings from pages 9-10."

And so on through Stage 9.

### Option B: Claude Code writes scripts, you execute

Prompt Claude Code to write each script, then run them yourself:

> "Write 01_extract_bracket.py per the Stage 1 spec in CLAUDE.md."

Then: `python scripts/01_extract_bracket.py`

### Network Limitation

**Claude Code can only reach package registries (pypi.org, npmjs.com, etc.).** It CANNOT fetch from barttorvik.com, kenpom.com, ESPN, DraftKings, or any odds aggregator.

All data comes from the PDF unless you manually provide external CSVs.

This means:
- **Market data is R1 lines only** (from PDF pages 5-6). No title/F4/region futures.
- **No KenPom efficiency values** beyond what's printed in the PDF team pages.
- **No injury data** unless you provide it.

The pipeline is designed to work PDF-only and flag data gaps in the validation report and handoff.

## After Pipeline Completes

### Verify outputs

```
data/output/
├── source_manifest.json      # Every source used/rejected
├── field_dictionary.json     # Canonical field definitions
├── teams_master.jsonl        # Full 68-team audit dataset
├── decision_config.json      # Downstream bracket logic
├── validation_report.json    # QA: readiness status + issues
└── prompt2_handoff.json      # THE deliverable for Prompt 2
```

Check `validation_report.json` for `readiness_status`. Fix any blockers before proceeding.

### Generate Prompt 2

Use `prompt2_builder.md` to generate the final bracket prompt. You can:

1. Feed `prompt2_builder.md` to Claude and ask it to generate the final prompt
2. Or manually assemble from the template in the builder

### Run Prompt 2

1. Open a new Claude.ai conversation with Opus (extended thinking enabled)
2. Paste the generated Prompt 2
3. Attach `prompt2_handoff.json`
4. Let it work through the bracket

## Key Design Decisions

### Why PDF-primary?
Network restrictions in Claude Code prevent external API access. The PDF contains a rich dataset: 9 ranking systems, efficiency metrics, Four Factors, shooting splits, player rosters, home/road splits, R1 lines, and S-curve positioning. This is enough for a strong bracket.

### Why entity_map is pre-built?
The PDF uses inconsistent team name formats (e.g., "N.C. State" vs "NC State", "GOnzaga" typo). Pre-building the entity map with all aliases and page numbers prevents join failures during extraction.

### Why separate prompts?
Context window management. The PDF extraction task is too large for a single conversation. Claude Code persists files between tool calls, so intermediate artifacts survive. Prompt 2 gets a clean, compact handoff in a fresh context window.

### Why extended thinking for Prompt 2?
A 63-game bracket with per-game composite scoring benefits from chain-of-thought reasoning. Extended thinking lets Claude work through each matchup methodically without compressing its reasoning into the output.
