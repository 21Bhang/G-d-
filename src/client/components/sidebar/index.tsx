/** Sidebar with chat history and new chat button */
import { useState, useEffect } from "hono/jsx";
import styles from "./styles.module.css";

interface ChatHistoryItem {
  id: string;
  title: string;
  timestamp: number;
  messages: any[];
}

interface SidebarProps {
  onNewChat: () => void;
  onLoadChat: (chatId: string) => void;
  currentChatId?: string;
  isOpen: boolean;
  onToggle: () => void;
}

export function Sidebar({ onNewChat, onLoadChat, currentChatId, isOpen, onToggle }: SidebarProps) {
  const [chatHistory, setChatHistory] = useState<ChatHistoryItem[]>([]);

  useEffect(() => {
    // Load chat history from localStorage
    const saved = localStorage.getItem("naath_chat_history");
    if (saved) {
      try {
        setChatHistory(JSON.parse(saved));
      } catch (e) {
        console.error("Failed to load chat history", e);
      }
    }
  }, []);

  return (
    <div class={`${styles.sidebar} ${isOpen ? styles.open : styles.closed}`}>
      <div class={styles.header}>
        <div class={styles.logo}>
          <button class={styles.toggleButton} onClick={onToggle} aria-label="Toggle sidebar">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M3 12h18M3 6h18M3 18h18"/>
            </svg>
          </button>
          {isOpen && <span class={styles.logoText}>Dayom Lab</span>}
        </div>
      </div>

      {isOpen && (
        <div class={styles.sidebarContent}>
          <button class={styles.newChatButton} onClick={onNewChat}>
            <svg 
              class={styles.icon} 
              width="18" 
              height="18" 
              viewBox="0 0 24 24" 
              fill="none" 
              stroke="currentColor"
            >
              <path d="M12 5v14M5 12h14" />
            </svg>
            <span>New chat</span>
          </button>

          <div class={styles.historySection}>
            <div class={styles.historyTitle}>Recent</div>
            {chatHistory.length === 0 && (
              <div class={styles.emptyHistory}>No previous chats</div>
            )}
            {chatHistory.map(chat => (
              <button
                key={chat.id}
                class={`${styles.historyItem} ${chat.id === currentChatId ? styles.active : ""}`}
                onClick={() => onLoadChat(chat.id)}
              >
                <svg class={styles.chatIcon} width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </svg>
                <span class={styles.chatTitle}>{chat.title}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
