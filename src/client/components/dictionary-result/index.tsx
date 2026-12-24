/** Dictionary result component - displays word cards */
import type { JSX } from "hono/jsx/jsx-runtime";
import type { SearchResult } from "../../../shared/types/dictionary.js";
import styles from "./styles.module.css";

interface DictionaryResultProps {
  results?: SearchResult[];
  notFound?: boolean;
  word?: string;
  hint?: string;
}

export function DictionaryResult(props: DictionaryResultProps) {
  const { results, notFound, word, hint } = props;

  if (notFound) {
    return (
      <div class={styles.container}>
        <div class={styles.notFound}>
          <p class={styles.notFoundMessage}>
            No results found for "<strong>{word}</strong>"
          </p>
          {hint && (
            <p class={styles.hint}>{hint}</p>
          )}
        </div>
      </div>
    );
  }

  if (!results || results.length === 0) {
    return null;
  }

  return (
    <div class={styles.container}>
      {results.map(result => (
        <div key={result.entry.id} class={styles.wordCard}>
          <div class={styles.header}>
            <div class={styles.mainWords}>
              <div class={styles.nuerWord}>{result.entry.nuer}</div>
              <div class={styles.englishWord}>{result.entry.english}</div>
            </div>
            {result.entry.partOfSpeech && (
              <span class={styles.partOfSpeech}>{result.entry.partOfSpeech}</span>
            )}
          </div>

          {result.matchType !== "exact" && (
            <div class={styles.matchType}>
              {result.matchType === "partial" && "Partial match"}
              {result.matchType === "fuzzy" && "Similar word"}
            </div>
          )}

          {result.entry.alternatives && result.entry.alternatives.length > 0 && (
            <div class={styles.alternatives}>
              <span class={styles.label}>Also:</span>
              {result.entry.alternatives.join(", ")}
            </div>
          )}

          {result.entry.examples && result.entry.examples.length > 0 && (
            <div class={styles.examples}>
              <h4 class={styles.examplesTitle}>Examples:</h4>
              {result.entry.examples.map((ex, idx) => (
                <div key={idx} class={styles.example}>
                  <div class={styles.exampleNuer}>{ex.nuer}</div>
                  <div class={styles.exampleEnglish}>{ex.english}</div>
                </div>
              ))}
            </div>
          )}

          <div class={styles.source}>
            Source: {result.entry.source}
            {result.entry.topicTitle && ` • ${result.entry.topicTitle}`}
          </div>
        </div>
      ))}
    </div>
  );
}
