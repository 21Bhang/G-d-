/** Dictionary chat hook - manages dictionary lookup state */
import { useState } from "hono/jsx";
import type { Message } from "../../shared/types/message.js";
import type { SearchResult } from "../../shared/types/dictionary.js";
import { readSSE } from "../lib/sse.js";
import { DictionaryResult } from "../components/dictionary-result/index.js";

export interface DictionaryData {
  results?: SearchResult[];
  suggestions?: Array<{ id: string; english: string; nuer: string }>;
  notFound?: boolean;
  word?: string;
}

export function useDictionaryChat() {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);

  const sendMessage = async () => {
    if (!input.trim()) return;

    const userMessage: Message = {
      content: input,
      id: crypto.randomUUID(),
      role: "user",
    };

    const assistantId = crypto.randomUUID();
    setMessages(prev => [
      ...prev,
      userMessage,
      { content: "", id: assistantId, role: "assistant" },
    ]);

    const searchWord = input;
    setInput("");
    setLoading(true);

    try {
      const state: DictionaryData = { results: [], word: searchWord };

      const result = await readSSE<any>({
        endpoint: "/dictionary",
        body: { word: searchWord },
        onOpen: () => setLoading(false),
        onEvent: (parsed) => {
          if (parsed.result) {
            state.results = [...(state.results || []), parsed.result];
          }
          else if (parsed.message) {
            state.notFound = true;
            state.hint = parsed.hint;
          }

          const content = <DictionaryResult {...state} />;
          setMessages(prev =>
            prev.map(m => (m.id === assistantId ? { ...m, content } : m)),
          );
        },
      });

      if (!result.ok) {
        setMessages(prev =>
          prev.map(m =>
            m.id === assistantId
              ? { ...m, content: `Error: ${result.error}` }
              : m,
          ),
        );
      }
    }
    catch (error) {
      setMessages(prev => [
        ...prev,
        {
          content: "Something went wrong.",
          id: crypto.randomUUID(),
          role: "assistant",
        },
      ]);
    }
    finally {
      setLoading(false);
    }
  };

  return {
    input,
    setInput,
    loading,
    messages,
    sendMessage,
    title: "Gɔdɛŋ",
    tagline: "Learn Thok Nath — Dictionary",
  };
}
