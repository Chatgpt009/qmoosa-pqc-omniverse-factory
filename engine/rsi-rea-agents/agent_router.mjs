/**
 * QMoosa RSI/REA Autonomous Agentic Router (Blueprint)
 * Uses the current `@google/genai` SDK (Interactions API).
 *
 * Setup (requires network + API key):
 *   npm install @google/genai
 *   $env:GEMINI_API_KEY="YOUR_KEY"
 *   node engine/rsi-rea-agents/agent_router.mjs
 *
 * Status: BLUEPRINT — does not fabricate model outputs when API key is missing.
 */

import fs from "node:fs";
import path from "node:path";

async function main() {
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    console.error("Missing GEMINI_API_KEY. Set it before invoking live agent routing.");
    process.exitCode = 1;
    return;
  }

  const { GoogleGenAI } = await import("@google/genai");
  const client = new GoogleGenAI({ apiKey });

  const slug = process.argv[2] || "emmy-noether";
  const tokensPath = path.resolve("registry/tokens.json");
  const tokens = JSON.parse(fs.readFileSync(tokensPath, "utf8"));
  const entry = tokens.find((t) => t.slug === slug);
  if (!entry) {
    console.error(`Token slug '${slug}' not found in registry/tokens.json`);
    process.exitCode = 1;
    return;
  }

  const interaction = await client.interactions.create({
    model: process.env.GEMINI_MODEL || "gemini-2.5-flash",
    system_instruction:
      "Draft concise, factual governance documentation referencing exact registry fields. Never invent on-chain addresses or fake cryptographic audit claims.",
    input: `Draft a 5-bullet governance summary and PQC migration note for this token entry:\n${JSON.stringify(entry, null, 2)}`,
  });

  console.log(JSON.stringify(interaction, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
