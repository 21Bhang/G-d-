/** Dictionary search engine with fuzzy matching */
import type { DictionaryEntry, SearchResult } from "../../shared/types/dictionary.js";
import { loadDictionary, loadExamples } from "./data-loaders.js";

/**
 * Search dictionary for a word (English or Nuer)
 */
export async function searchDictionary(query: string): Promise<SearchResult[]> {
  const dictionary = await loadDictionary();
  const examples = await loadExamples();
  const results: SearchResult[] = [];

  const normalizedQuery = query.toLowerCase().trim();

  // 1. Exact match in English
  if (dictionary.english[normalizedQuery]) {
    for (const id of dictionary.english[normalizedQuery]) {
      const entry = dictionary.entries[id];
      if (entry) {
        const enrichedEntry = await enrichWithExamples(entry, examples);
        results.push({
          entry: enrichedEntry,
          relevance: 1.0,
          matchType: "exact",
        });
      }
    }
  }

  // 2. Exact match in Nuer (case-sensitive, preserves diacritics)
  if (dictionary.nuer[query.trim()]) {
    for (const id of dictionary.nuer[query.trim()]) {
      const entry = dictionary.entries[id];
      if (entry && !results.find(r => r.entry.id === entry.id)) {
        const enrichedEntry = await enrichWithExamples(entry, examples);
        results.push({
          entry: enrichedEntry,
          relevance: 1.0,
          matchType: "exact",
        });
      }
    }
  }

  // 3. Partial match in English
  if (results.length === 0) {
    for (const [word, ids] of Object.entries(dictionary.english)) {
      if (word.includes(normalizedQuery) || normalizedQuery.includes(word)) {
        for (const id of ids) {
          const entry = dictionary.entries[id];
          if (entry && !results.find(r => r.entry.id === entry.id)) {
            const enrichedEntry = await enrichWithExamples(entry, examples);
            results.push({
              entry: enrichedEntry,
              relevance: 0.7,
              matchType: "partial",
            });
          }
        }
      }
    }
  }

  // 4. Fuzzy match (Levenshtein distance)
  if (results.length === 0) {
    for (const [word, ids] of Object.entries(dictionary.english)) {
      const distance = levenshteinDistance(normalizedQuery, word);
      if (distance <= 2) { // Allow up to 2 character differences
        for (const id of ids) {
          const entry = dictionary.entries[id];
          if (entry && !results.find(r => r.entry.id === entry.id)) {
            const enrichedEntry = await enrichWithExamples(entry, examples);
            results.push({
              entry: enrichedEntry,
              relevance: 0.5,
              matchType: "fuzzy",
            });
          }
        }
      }
    }
  }

  // Sort by relevance
  results.sort((a, b) => b.relevance - a.relevance);

  // Limit to top 10 results
  return results.slice(0, 10);
}

/**
 * Enrich dictionary entry with example sentences
 */
async function enrichWithExamples(
  entry: DictionaryEntry,
  examples: Array<{ nuer: string; english: string; category?: string }>,
): Promise<DictionaryEntry> {
  const nuerWord = entry.nuer.toLowerCase();
  const englishWord = entry.english.toLowerCase();

  const relevantExamples = examples
    .filter(ex =>
      ex.nuer.toLowerCase().includes(nuerWord) || ex.english.toLowerCase().includes(englishWord))
    .slice(0, 3); // Limit to 3 examples

  return {
    ...entry,
    examples: relevantExamples.length > 0 ? relevantExamples : entry.examples,
  };
}

/**
 * Calculate Levenshtein distance between two strings
 */
function levenshteinDistance(a: string, b: string): number {
  const matrix: number[][] = [];

  for (let i = 0; i <= b.length; i++) {
    matrix[i] = [i];
  }

  for (let j = 0; j <= a.length; j++) {
    matrix[0][j] = j;
  }

  for (let i = 1; i <= b.length; i++) {
    for (let j = 1; j <= a.length; j++) {
      if (b.charAt(i - 1) === a.charAt(j - 1)) {
        matrix[i][j] = matrix[i - 1][j - 1];
      }
      else {
        matrix[i][j] = Math.min(
          matrix[i - 1][j - 1] + 1, // substitution
          matrix[i][j - 1] + 1, // insertion
          matrix[i - 1][j] + 1, // deletion
        );
      }
    }
  }

  return matrix[b.length][a.length];
}

/**
 * Get a random word for suggestions
 */
export async function getRandomWord(): Promise<DictionaryEntry | null> {
  const dictionary = await loadDictionary();
  const entries = Object.values(dictionary.entries);

  if (entries.length === 0) return null;

  const randomIndex = Math.floor(Math.random() * entries.length);
  return entries[randomIndex];
}

/**
 * Get suggested words based on category or frequency
 */
export async function getSuggestedWords(limit = 5): Promise<DictionaryEntry[]> {
  const dictionary = await loadDictionary();
  const entries = Object.values(dictionary.entries);

  // For now, return random words
  // TODO: Implement smart suggestions based on user progress
  const shuffled = entries.sort(() => 0.5 - Math.random());
  return shuffled.slice(0, limit);
}
