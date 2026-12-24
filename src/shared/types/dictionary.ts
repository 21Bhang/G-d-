/** Dictionary types for Nuer-English lookup */

export interface DictionaryEntry {
  id: string;
  english: string;
  nuer: string;
  partOfSpeech?: string;
  alternatives?: string[];
  examples?: ExamplePair[];
  source: string;
  topicNumber?: string;
  topicTitle?: string;
  category?: string;
  url?: string;
}

export interface ExamplePair {
  nuer: string;
  english: string;
  category?: string;
  pattern?: string;
}

export interface SearchResult {
  entry: DictionaryEntry;
  relevance: number;
  matchType: "exact" | "partial" | "fuzzy";
}

export interface DictionaryIndex {
  english: Record<string, string[]>; // word -> entry IDs
  nuer: Record<string, string[]>; // word -> entry IDs
  entries: Record<string, DictionaryEntry>; // entry ID -> entry
  metadata: {
    totalEntries: number;
    version: string;
    lastUpdated: string;
  };
}
