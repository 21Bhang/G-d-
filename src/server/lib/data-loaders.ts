/** Data loaders for Nuer language resources */
import { readFile } from "node:fs/promises";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import type { DictionaryEntry, DictionaryIndex } from "../../shared/types/dictionary.js";
import type { ExamplePair } from "../../shared/types/dictionary.js";
import type { Story, StoryCollection } from "../../shared/types/story.js";
import type { GrammarTopic, GrammarRule } from "../../shared/types/grammar.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const DATA_DIR = join(__dirname, "..", "..", "..", ".data", "raw");

// Cache for loaded data  - will be rebuilt on each server restart
let dictionaryCache: DictionaryIndex | null = null;
let examplesCache: ExamplePair[] | null = null;
let storiesCache: StoryCollection | null = null;
let systemPromptCache: string | null = null;

/**
 * Load and index the unified dictionary
 */
export async function loadDictionary(): Promise<DictionaryIndex> {
  if (dictionaryCache) return dictionaryCache;

  try {
    const path = join(DATA_DIR, "unified_dictionary.json");
    const data = await readFile(path, "utf-8");
    const parsed = JSON.parse(data);

    const index: DictionaryIndex = {
      english: {},
      nuer: {},
      entries: {},
      metadata: {
        totalEntries: parsed.metadata?.totalEntries || 0,
        version: parsed.metadata?.version || "1.0",
        lastUpdated: new Date().toISOString(),
      },
    };

    // Index all entries
    for (const entry of parsed.entries || []) {
      // Create unique ID by prefixing with source
      const uniqueId = `${entry.source}_${entry.id}`;
      
      const dictEntry: DictionaryEntry = {
        id: uniqueId,
        english: entry.english,
        nuer: entry.nuer,
        partOfSpeech: entry.partOfSpeech,
        alternatives: entry.alternatives || [],
        examples: entry.examples || [],
        source: entry.source || "unified_dictionary",
      };

      index.entries[uniqueId] = dictEntry;

      // Index by English (normalized lowercase)
      const englishKey = entry.english.toLowerCase();
      if (!index.english[englishKey]) {
        index.english[englishKey] = [];
      }
      index.english[englishKey].push(uniqueId);

      // Index by Nuer (exact match - preserve diacritics)
      const nuerKey = entry.nuer;
      if (!index.nuer[nuerKey]) {
        index.nuer[nuerKey] = [];
      }
      index.nuer[nuerKey].push(uniqueId);
    }

    dictionaryCache = index;
    return index;
  }
  catch (error) {
    console.error("Failed to load dictionary:", error);
    throw new Error("Dictionary data unavailable");
  }
}

/**
 * Load ELB vocabulary as additional dictionary entries
 */
export async function loadELBVocabulary(): Promise<DictionaryEntry[]> {
  try {
    const path = join(DATA_DIR, "elb_vocabulary.json");
    const data = await readFile(path, "utf-8");
    const parsed = JSON.parse(data);

    return (parsed.entries || []).map((entry: any) => ({
      id: `elb_${entry.row_number || Math.random()}`,
      english: entry.english,
      nuer: entry.nuer,
      partOfSpeech: entry.category,
      source: "elb_vocabulary",
      topicNumber: entry.topic_number,
      topicTitle: entry.topic_title,
      url: entry.url,
    }));
  }
  catch (error) {
    console.error("Failed to load ELB vocabulary:", error);
    return [];
  }
}

/**
 * Load curated example sentences
 */
export async function loadExamples(): Promise<ExamplePair[]> {
  if (examplesCache) return examplesCache;

  try {
    const path = join(DATA_DIR, "examples.json");
    const data = await readFile(path, "utf-8");
    const parsed = JSON.parse(data);

    examplesCache = (parsed.examples || []).map((ex: any) => ({
      nuer: ex.nuer,
      english: ex.english,
      category: ex.category,
      pattern: ex.pattern,
    }));

    return examplesCache;
  }
  catch (error) {
    console.error("Failed to load examples:", error);
    return [];
  }
}

/**
 * Load ASB stories
 */
export async function loadStories(): Promise<StoryCollection> {
  if (storiesCache) return storiesCache;

  try {
    const path = join(DATA_DIR, "asb_corpus.json");
    const data = await readFile(path, "utf-8");
    const parsed = JSON.parse(data);

    // Group pages by story
    const storiesMap = new Map<string, any>();

    for (const page of parsed.pages || []) {
      const storyId = page.story_id || "unknown";
      if (!storiesMap.has(storyId)) {
        storiesMap.set(storyId, {
          id: storyId,
          title: {
            nuer: page.story_title_nuer || "Unknown",
            english: page.story_title_english || "Unknown",
          },
          level: page.level || 1,
          pages: [],
          metadata: {
            source: "African Storybook Project",
            license: "CC BY 4.0",
          },
        });
      }

      storiesMap.get(storyId)!.pages.push({
        pageNumber: page.page_number || 0,
        nuer: page.nuer_text || "",
        english: page.english_text || "",
        imageUrl: page.image_url,
      });
    }

    const stories = Array.from(storiesMap.values());

    // Sort pages within each story
    stories.forEach(story => {
      story.pages.sort((a, b) => a.pageNumber - b.pageNumber);
    });

    const levels = [...new Set(stories.map(s => s.level))].sort();

    storiesCache = {
      stories,
      totalStories: stories.length,
      levels,
    };

    return storiesCache;
  }
  catch (error) {
    console.error("Failed to load stories:", error);
    return { stories: [], totalStories: 0, levels: [] };
  }
}

/**
 * Load system prompt for conversation AI
 */
export async function loadSystemPrompt(): Promise<string> {
  if (systemPromptCache) return systemPromptCache;

  try {
    const path = join(DATA_DIR, "system_prompt.md");
    systemPromptCache = await readFile(path, "utf-8");
    return systemPromptCache;
  }
  catch (error) {
    console.error("Failed to load system prompt:", error);
    return "You are Gɔdɛŋ, a helpful assistant for writing in Nuer language.";
  }
}

/**
 * Load grammar rules
 */
export async function loadGrammarRules(): Promise<GrammarTopic[]> {
  try {
    const path = join(DATA_DIR, "THOK_NATH_GRAMMAR_RULES.md");
    const markdown = await readFile(path, "utf-8");

    // Parse markdown into topics
    // This is a simplified parser - enhance as needed
    const topics: GrammarTopic[] = [];
    
    // For now, return a basic structure
    // TODO: Implement full markdown parsing
    topics.push({
      id: "pronouns",
      title: "Subject Pronouns",
      order: 1,
      rules: [{
        id: "pronouns_basic",
        title: "Subject Pronouns",
        topic: "pronouns",
        explanation: "Nuer has 6 subject pronouns that do not distinguish gender in third person.",
        table: [
          { nuer: "Ɣän", english: "I" },
          { nuer: "Kɔn / Nɛy", english: "We" },
          { nuer: "Ji̱n", english: "You (singular)" },
          { nuer: "Jɛn", english: "He / She" },
          { nuer: "Yiɛn", english: "You (plural)" },
          { nuer: "Kɛn", english: "They" },
        ],
        examples: [
          { nuer: "Ɣän ɛ ŋi̱i̱c", english: "I am a teacher" },
          { nuer: "Jɛn ɛ puur", english: "He/She is a farmer" },
        ],
      }],
    });

    return topics;
  }
  catch (error) {
    console.error("Failed to load grammar rules:", error);
    return [];
  }
}

/**
 * Load ELB conversation data
 */
export async function loadConversations(): Promise<ExamplePair[]> {
  try {
    const path = join(DATA_DIR, "elb_conversation.json");
    const data = await readFile(path, "utf-8");
    const parsed = JSON.parse(data);

    return (parsed.entries || []).map((entry: any) => ({
      nuer: entry.nuer,
      english: entry.english,
      category: "conversation",
    }));
  }
  catch (error) {
    console.error("Failed to load conversations:", error);
    return [];
  }
}
