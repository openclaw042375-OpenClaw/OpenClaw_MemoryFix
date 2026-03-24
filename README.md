# OpenClaw Memory Fix — 3-Layer Memory Stack

Three-layer memory upgrade for OpenClaw. Tunes LCM for better short-term retention, adds LanceDB vector embeddings for cross-session semantic recall, and integrates QMD hybrid search (BM25 + vector + LLM reranking) via MCP — giving every agent searchable access to all workspaces and conversation history. Fully local, no API costs.

---

## The Problem

Out of the box, OpenClaw ships with one memory layer: the **LCM (Lossless Context Manager)**. It compresses older messages to keep your context window from overflowing.

For short conversations, it works fine. But it breaks down fast:

- **Keyword-only search (FTS5)** — if the exact word isn't in the summary, you get nothing
- **No semantic understanding** — "Docker setup" and "container configuration" don't match
- **No cross-session recall** — once a conversation ends, that context fades
- **Agents are siloed** — they can't search each other's history or workspaces

The result: you repeat yourself every session. Your agents don't build on past work.

---

## The Solution: Three Layers

| Layer | Tool | Role | Persistence | Search Type |
|-------|------|------|-------------|-------------|
| 1 | **LCM** (lossless-claw) | Short-term / working memory | Current session | Compression-based |
| 2 | **LanceDB** (memory-lancedb) | Long-term / cross-session | Permanent (disk) | Vector / semantic |
| 3 | **QMD** | Deep retrieval / cross-workspace | Permanent (indexed) | Hybrid: BM25 + vector + LLM rerank |

### Layer 1: LCM — Short-Term Memory

What OpenClaw already gives you, tuned for better retention.

- `freshTailCount: 32` — last 32 messages stay fully intact
- `contextThreshold: 0.75` — compression starts at 75% capacity
- `incrementalMaxDepth: -1` — no limit on compression depth

### Layer 2: LanceDB — Vector Memory

Captures conversation fragments as vector embeddings automatically.

- Uses OpenAI `text-embedding-3-small` (1,536 dimensions)
- **autoCapture** — every meaningful exchange gets embedded
- **autoRecall** — semantic search runs before every agent response
- Stored locally on disk

### Layer 3: QMD — Deep Retrieval Engine

Hybrid search engine connected to OpenClaw as an **MCP server**.

- **BM25** — keyword matching
- **Vector search** — semantic similarity via local `embeddinggemma-300M`
- **LLM reranking** — local `qwen3-reranker-0.6B` re-scores results by relevance
- **Fully local** — three models (~2GB total), zero API costs for search
- **Shared** — every agent queries the same knowledge base via MCP

---

## How They Work Together

```
Live Conversation
       │
       ▼
┌─────────────┐
│  Layer 1     │  LCM keeps the current session sharp.
│  LCM         │  Recent messages preserved, older ones compressed.
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Layer 2     │  LanceDB captures key moments as embeddings.
│  LanceDB     │  autoRecall pulls relevant past-session context.
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Layer 3     │  QMD searches ALL workspaces, agent definitions,
│  QMD (MCP)   │  and conversation history with hybrid ranking.
└─────────────┘
```

Think of it as:
- **LCM** = what you're thinking about right now
- **LanceDB** = what you remember from last week
- **QMD** = searching your entire journal going back months

---

## What This Fixes

| Problem | Layer | How |
|---------|-------|-----|
| Agents forgetting context mid-session | LCM | Tuned freshTailCount and threshold |
| No recall across sessions | LanceDB | Embeddings persist and are searched automatically |
| Keyword search missing relevant results | QMD | Semantic search + LLM reranking |
| Agents siloed from each other | QMD via MCP | Shared knowledge base across all agents |

---

## Setup Guide

### Prerequisites

- OpenClaw installed and running (Docker or native)
- Node.js 18+
- An OpenAI API key (for LanceDB embeddings only — QMD search is fully local)

---

### Step 1: Tune LCM (lossless-claw)

If you don't already have it, install the plugin:

```bash
# Inside your OpenClaw container or environment
npm install @martian-engineering/lossless-claw
```

Add or update the plugin config in your `openclaw.json`:

```json
{
  "plugins": {
    "allow": ["lossless-claw"],
    "slots": {
      "contextEngine": "lossless-claw"
    },
    "entries": {
      "lossless-claw": {
        "enabled": true,
        "config": {
          "freshTailCount": 32,
          "contextThreshold": 0.75,
          "incrementalMaxDepth": -1
        }
      }
    }
  }
}
```

> See [templates/openclaw-plugins.json](templates/openclaw-plugins.json) for the full plugin block with all three layers.

---

### Step 2: Add LanceDB Vector Memory

Add `memory-lancedb` to your `openclaw.json` plugins:

```json
{
  "plugins": {
    "allow": ["lossless-claw", "memory-lancedb"],
    "slots": {
      "memory": "memory-lancedb",
      "contextEngine": "lossless-claw"
    },
    "entries": {
      "memory-lancedb": {
        "enabled": true,
        "config": {
          "embedding": {
            "apiKey": "${OPENAI_API_KEY}",
            "model": "text-embedding-3-small",
            "dimensions": 1536
          },
          "dbPath": "/home/node/.openclaw/memory/lancedb",
          "autoCapture": true,
          "autoRecall": true,
          "captureMaxChars": 500
        }
      }
    }
  }
}
```

**Notes:**
- `dbPath` uses the container path if running Docker. Adjust for native installs.
- Set your `OPENAI_API_KEY` in the `env` section of `openclaw.json` or as a system environment variable.
- `autoCapture` and `autoRecall` should both be `true` — this is what makes it hands-free.

---

### Step 3: Install and Configure QMD

#### 3a. Install QMD globally

```bash
npm install -g qmd
```

QMD will download three local models (~2GB total) on first run:
- `embeddinggemma-300M` — embedding model for vector search
- `qwen3-reranker-0.6B` — LLM reranker
- `qmd-query-expansion-1.7B` — query expansion model

#### 3b. Create your data directory

Pick a location for QMD's data. We'll use `D:\qmd-data` as an example (works on any drive/path):

```bash
mkdir -p /d/qmd-data/{config,cache,scripts,summaries}
```

#### 3c. Configure the index

Copy the template and edit the paths:

```bash
cp templates/index.yml.example /d/qmd-data/config/index.yml
```

Edit `index.yml` and replace the placeholder paths with your actual OpenClaw directories:

```yaml
global_context: OpenClaw AI agent system knowledge base

collections:
  agent-workspaces:
    path: /path/to/your/.openclaw/agency-agents
    pattern: "**/*.md"
    context:
      /: Agent workspace files and task outputs
    includeByDefault: true

  agent-definitions:
    path: /path/to/your/.openclaw/agents
    pattern: "**/*.md"
    context:
      /: Agent configuration and persona definitions
    includeByDefault: true

  main-workspace:
    path: /path/to/your/.openclaw/workspace
    pattern: "**/*.md"
    ignore:
      - node_modules/**
      - .git/**
      - dist/**
    context:
      /: Main workspace documents and project files
    includeByDefault: true

  conversation-history:
    path: /path/to/your/qmd-data/summaries
    pattern: "**/*.md"
    context:
      "": Summarized conversation history from LCM
```

> See [templates/index.yml.example](templates/index.yml.example) for the full template.

#### 3d. Export LCM conversation summaries

Copy the export script:

```bash
cp scripts/export-lcm-summaries.js /d/qmd-data/scripts/
```

Run it:

```bash
cd /d/qmd-data/scripts
node export-lcm-summaries.js
```

This reads your `lcm.db` (OpenClaw's conversation database), extracts root-level summaries, and writes them as markdown files into your summaries directory. QMD then indexes these.

#### 3e. Build the index

```bash
export QMD_CONFIG_DIR=/d/qmd-data/config
export XDG_CACHE_HOME=/d/qmd-data/cache

qmd update    # Scan and index all collections
qmd embed     # Generate embeddings for vector search
```

#### 3f. Start the MCP daemon

```bash
qmd mcp --http --daemon --port 8181
```

#### 3g. Connect to OpenClaw

Add the QMD MCP server to your `.mcp.json` file (in your OpenClaw root directory):

```json
{
  "mcpServers": {
    "qmd": {
      "url": "http://host.docker.internal:8181/mcp"
    }
  }
}
```

> Use `http://host.docker.internal:8181/mcp` for Docker, or `http://localhost:8181/mcp` for native installs.

#### 3h. Automate with a startup script

**Windows** — copy and edit `scripts/sync-and-start.bat`:
```batch
@echo off
set QMD_CONFIG_DIR=D:\qmd-data\config
set XDG_CACHE_HOME=D:\qmd-data\cache

echo Exporting LCM summaries...
cd /d D:\qmd-data\scripts
node export-lcm-summaries.js

echo Updating QMD index...
qmd update
qmd embed

echo Starting QMD MCP daemon...
qmd mcp --http --daemon --port 8181
```

**Linux/Mac** — copy and edit `scripts/sync-and-start.sh`:
```bash
#!/bin/bash
export QMD_CONFIG_DIR=/path/to/qmd-data/config
export XDG_CACHE_HOME=/path/to/qmd-data/cache

echo "Exporting LCM summaries..."
cd /path/to/qmd-data/scripts
node export-lcm-summaries.js

echo "Updating QMD index..."
qmd update
qmd embed

echo "Starting QMD MCP daemon..."
qmd mcp --http --daemon --port 8181
```

---

## File Structure

```
OpenClaw_MemoryFix/
├── README.md                              # This file
├── OpenClaw_MemoryFix_Guide.pdf           # Printable setup guide
├── templates/
│   ├── openclaw-plugins.json              # Full plugin config block
│   ├── index.yml.example                  # QMD index config template
│   └── mcp.json.example                   # MCP server config template
└── scripts/
    ├── export-lcm-summaries.js            # Exports LCM summaries for QMD
    ├── sync-and-start.bat                 # Windows automation script
    └── sync-and-start.sh                  # Linux/Mac automation script
```

---

## FAQ

**Q: Does QMD require an API key?**
No. QMD search runs entirely on local models. The only API key needed is for LanceDB's OpenAI embeddings (Layer 2).

**Q: How much disk space does this need?**
About 2GB for QMD's local models, plus your index size (typically small — a few hundred MB for thousands of documents).

**Q: Can I skip LanceDB and just use QMD?**
Yes, but you lose automatic in-conversation capture and recall. LanceDB works passively inside OpenClaw. QMD is a search tool agents query on demand. They complement each other.

**Q: Does this work on Linux/Mac?**
Yes. All three components are cross-platform. Just adjust the paths in the config files and use the `.sh` script instead of `.bat`.

**Q: How do I keep the index up to date?**
Run `sync-and-start.bat` (or `.sh`) periodically, or set it as a scheduled task / cron job. It exports new LCM summaries and rebuilds the index.

---

## Credits

Built by [@openclaw042375-OpenClaw](https://github.com/openclaw042375-OpenClaw) with Claude.

If this helped you, star the repo and share it with the OpenClaw community.

---

## License

MIT
