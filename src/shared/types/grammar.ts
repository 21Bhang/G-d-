/** Grammar types for Nuer language rules and exercises */

export interface GrammarRule {
  id: string;
  title: string;
  topic: string;
  explanation: string;
  table?: GrammarTableRow[];
  examples: ExampleSentence[];
  exercises?: Exercise[];
  notes?: string[];
}

export interface GrammarTableRow {
  nuer: string;
  english: string;
  notes?: string;
}

export interface ExampleSentence {
  nuer: string;
  english: string;
  breakdown?: WordBreakdown[];
}

export interface WordBreakdown {
  word: string;
  gloss: string;
  partOfSpeech?: string;
}

export interface Exercise {
  id: string;
  type: "multiple-choice" | "fill-blank" | "translate" | "match";
  question: string;
  answer: string;
  alternatives?: string[];
  hint?: string;
}

export interface GrammarTopic {
  id: string;
  title: string;
  rules: GrammarRule[];
  order: number;
}
