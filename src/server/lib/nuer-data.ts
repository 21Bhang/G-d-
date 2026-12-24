import { readFile } from "node:fs/promises";
import { join } from "node:path";

const DATA_DIR = join(process.cwd(), ".data", "raw");
const GRAMMAR_EXPLANATION_RE = /^in (?:the )?nuer(?: language)?\b/i;

type JsonRecord = Record<string, unknown>;

function isRecord(value: unknown): value is JsonRecord {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function records(value: unknown): JsonRecord[] {
  return Array.isArray(value) ? value.filter(isRecord) : [];
}

async function readJson(name: string): Promise<JsonRecord | null> {
  try {
    const parsed: unknown = JSON.parse(await readFile(join(DATA_DIR, name), "utf8"));
    return isRecord(parsed) ? parsed : null;
  }
  catch {
    return null;
  }
}

export function normalizeNuer(text: string): string {
  return text
    .normalize("NFC")
    .toLowerCase()
    .replace(/\u03B5/g, "\u025B")
    .replace(/\u0320/g, "\u0331")
    .replace(/\u0332/g, "\u0331")
    .replace(/\u1ECB/g, "i\u0331")
    .replace(/\u0511/g, "\u025B")
    .replace(/\u0264/g, "\u0263")
    .replace(/\u00E2\u20AC[\u0098\u009C\u009D\u02DC\u2018\u201C\u201D\u2013\u2014\u2026]?/g, "")
    .replace(/[\u0080-\u009F\u20AC]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function isGrammarExplanation(entry: JsonRecord): boolean {
  const title = typeof entry.topic_title === "string" ? entry.topic_title : "";
  const nuer = typeof entry.nuer === "string" ? entry.nuer : "";
  return title.endsWith("- Rule") || GRAMMAR_EXPLANATION_RE.test(nuer);
}

export async function loadNuerCorpus(): Promise<string[]> {
  const seen = new Set<string>();
  const sentences: string[] = [];

  const add = (value: unknown) => {
    if (typeof value !== "string")
      return;
    const normalized = normalizeNuer(value);
    if (!normalized || seen.has(normalized))
      return;
    seen.add(normalized);
    sentences.push(normalized);
  };

  const addAlternatives = (entry: JsonRecord) => {
    if (Array.isArray(entry.alternatives)) {
      for (const alternative of entry.alternatives)
        add(alternative);
    }
  };

  const asb = await readJson("asb_corpus.json");
  for (const entry of records(asb?.entries))
    add(entry.nuer_sentence);

  for (const file of ["elb_conversation.json", "elb_structures.json", "elb_vocabulary.json"]) {
    const data = await readJson(file);
    for (const entry of records(data?.entries))
      add(entry.nuer);
  }

  const examples = await readJson("examples.json");
  for (const entry of records(examples?.examples))
    add(entry.nuer);

  for (const file of ["elb_grammar.json", "grammar.json"]) {
    const data = await readJson(file);
    for (const entry of records(data?.entries)) {
      if (!isGrammarExplanation(entry))
        add(entry.nuer);
    }
  }

  const unified = await readJson("unified_dictionary.json");
  for (const entry of records(unified?.entries)) {
    add(entry.nuer);
    addAlternatives(entry);
  }

  const indexed = await readJson("english_nuer_indexed.json");
  if (isRecord(indexed?.index)) {
    for (const entry of Object.values(indexed.index).flatMap(records)) {
      add(entry.nuer);
      addAlternatives(entry);
    }
  }

  return sentences;
}
