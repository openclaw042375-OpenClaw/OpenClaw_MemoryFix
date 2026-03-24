/**
 * Export LCM summaries from lcm.db as markdown files for QMD indexing.
 *
 * Reads root-level summaries (those not consumed by a parent condensation)
 * from each conversation and writes them as markdown files.
 *
 * File structure:
 *   <output_dir>/
 *     <conversation_id>-<title_slug>/
 *       summary-<summary_id>.md
 *
 * Each file contains the summary content with frontmatter for context.
 *
 * Usage: node export-lcm-summaries.js [--force] [--output /path/to/output]
 *   --force:  Re-export all summaries, even if files already exist
 *   --output: Override the default output directory
 *
 * Environment:
 *   OPENCLAW_HOME: Path to your .openclaw directory (default: ~/.openclaw)
 *   QMD_SUMMARIES_DIR: Output directory for summaries (default: ./summaries)
 */

const Database = require("better-sqlite3");
const fs = require("fs");
const path = require("path");

// Configuration — adjust these or use environment variables
const OPENCLAW_HOME =
  process.env.OPENCLAW_HOME ||
  path.join(process.env.HOME || process.env.USERPROFILE, ".openclaw");

const LCM_DB_PATH = path.join(OPENCLAW_HOME, "lcm.db");

// Default output: sibling "summaries" directory, overridable via env or --output flag
const DEFAULT_OUTPUT =
  process.env.QMD_SUMMARIES_DIR || path.join(process.cwd(), "..", "summaries");

const FORCE = process.argv.includes("--force");

function getOutputDir() {
  const idx = process.argv.indexOf("--output");
  if (idx !== -1 && process.argv[idx + 1]) {
    return process.argv[idx + 1];
  }
  return DEFAULT_OUTPUT;
}

function slugify(text) {
  if (!text) return "untitled";
  return text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 60);
}

function main() {
  const OUTPUT_DIR = getOutputDir();

  console.log(`LCM database: ${LCM_DB_PATH}`);
  console.log(`Output directory: ${OUTPUT_DIR}`);

  if (!fs.existsSync(LCM_DB_PATH)) {
    console.error(`LCM database not found at ${LCM_DB_PATH}`);
    console.error(
      "Set OPENCLAW_HOME to your .openclaw directory if it's not in the default location."
    );
    process.exit(1);
  }

  const db = new Database(LCM_DB_PATH, { readonly: true });

  // Get all conversations
  const conversations = db
    .prepare(
      `SELECT conversation_id, session_id, title, created_at, updated_at
       FROM conversations
       ORDER BY updated_at DESC`
    )
    .all();

  console.log(`Found ${conversations.length} conversations`);

  // Get root summaries: summaries that are NOT children of any other summary
  // These represent the highest-level compacted knowledge
  const rootSummaries = db
    .prepare(
      `SELECT s.summary_id, s.conversation_id, s.kind, s.depth,
              s.content, s.token_count, s.earliest_at, s.latest_at,
              s.descendant_count, s.descendant_token_count
       FROM summaries s
       WHERE s.summary_id NOT IN (
         SELECT sp.summary_id FROM summary_parents sp
       )
       ORDER BY s.conversation_id, s.earliest_at`
    )
    .all();

  console.log(`Found ${rootSummaries.length} root summaries`);

  // Build conversation lookup
  const convMap = new Map();
  for (const c of conversations) {
    convMap.set(c.conversation_id, c);
  }

  // Track stats
  let created = 0;
  let skipped = 0;

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  for (const summary of rootSummaries) {
    const conv = convMap.get(summary.conversation_id);
    const convTitle = conv?.title || "untitled";
    const convSlug = slugify(convTitle);
    const dirName = `${summary.conversation_id}-${convSlug}`;
    const dirPath = path.join(OUTPUT_DIR, dirName);
    const fileName = `summary-${summary.summary_id}.md`;
    const filePath = path.join(dirPath, fileName);

    if (!FORCE && fs.existsSync(filePath)) {
      skipped++;
      continue;
    }

    fs.mkdirSync(dirPath, { recursive: true });

    const dateRange =
      summary.earliest_at && summary.latest_at
        ? `${summary.earliest_at} to ${summary.latest_at}`
        : summary.earliest_at || "unknown";

    const header = [
      `# ${convTitle}`,
      "",
      `> Conversation ${summary.conversation_id} | ${summary.kind} summary (depth ${summary.depth})`,
      `> Date range: ${dateRange}`,
      `> Covers ${summary.descendant_count} messages (${summary.descendant_token_count} tokens)`,
      "",
      "---",
      "",
    ].join("\n");

    fs.writeFileSync(filePath, header + summary.content + "\n", "utf-8");
    created++;
  }

  db.close();

  console.log(
    `\nExport complete: ${created} created, ${skipped} skipped (already exist)`
  );
  console.log(`Output directory: ${OUTPUT_DIR}`);
}

main();
