/** Conversation chat hook - ChatGPT-style Nuer AI practice */
import { useState, useEffect } from "hono/jsx";
import type { Message } from "../../shared/types/message.js";
import { readSSE } from "../lib/sse.js";

export function useConversationChat() {
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  
  // Load chat from session if available, otherwise start empty
  const [messages, setMessages] = useState<Message[]>(() => {
    const loadedChat = sessionStorage.getItem("loaded_chat");
    if (loadedChat) {
      try {
        const chat = JSON.parse(loadedChat);
        sessionStorage.removeItem("loaded_chat"); // Clear after loading
        return chat.messages || [];
      } catch (e) {
        console.error("Failed to load chat", e);
      }
    }
    return [];
  });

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

    setInput("");
    setLoading(true);

    try {
      let responseText = "";

      const result = await readSSE<any>({
        endpoint: "/conversation",
        body: { message: userMessage.content, language: "both" },
        onOpen: () => setLoading(false),
        onEvent: (parsed) => {
          if (parsed.word) {
            responseText += (responseText ? " " : "") + parsed.word;
            setMessages(prev =>
              prev.map(m => (m.id === assistantId ? { ...m, content: responseText } : m)),
            );
          }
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
          content: "Something went wrong. Please try again.",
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
    tagline: "Learn Thok Nath — Conversation Practice",
  };
}
