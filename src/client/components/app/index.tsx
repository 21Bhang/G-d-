/** Root app layout — wraps a page's chat hook with sidebar, message list, and chat input. */
import type { JSX } from "hono/jsx/jsx-runtime";
import { useEffect, useState } from "hono/jsx";

import type { ChatState } from "../../context/chat-context.js";
import { ChatProvider } from "../../context/chat-provider.js";
import { useAutoScroll } from "../../hooks/use-auto-scroll.js";
import { ChatInput } from "../chat-input/index.js";
import { MessageList } from "../message-list/index.js";
import { Sidebar } from "../sidebar/index.js";
import styles from "./styles.module.css";

export function App({ chat, slots }: { chat: ChatState; slots?: { belowHeader?: JSX.Element; aboveChat?: JSX.Element } }) {
  const {
    loading,
    messages,
    sendMessage,
  } = chat;
  
  const [currentChatId, setCurrentChatId] = useState<string>(() => {
    return sessionStorage.getItem("current_chat_id") || crypto.randomUUID();
  });

  const [sidebarOpen, setSidebarOpen] = useState(true);

  const {
    ref: chatRef,
    handleScroll,
    scrollToBottom,
  } = useAutoScroll([messages, loading]);

  // Save chat to history whenever messages change
  useEffect(() => {
    if (messages.length > 1) { // Only save if there are actual messages (not just welcome)
      saveChatToHistory();
    }
  }, [messages]);

  const saveChatToHistory = () => {
    try {
      const history = JSON.parse(localStorage.getItem("naath_chat_history") || "[]");
      
      // Generate title from first user message
      const firstUserMessage = messages.find(m => m.role === "user");
      const title = firstUserMessage 
        ? firstUserMessage.content.slice(0, 50) + (firstUserMessage.content.length > 50 ? "..." : "")
        : "New conversation";

      // Update or add current chat
      const existingIndex = history.findIndex((h: any) => h.id === currentChatId);
      const chatData = {
        id: currentChatId,
        title,
        timestamp: Date.now(),
        messages: messages.map(m => ({
          id: m.id,
          role: m.role,
          content: typeof m.content === "string" ? m.content : "",
        })),
      };

      if (existingIndex >= 0) {
        history[existingIndex] = chatData;
      } else {
        history.unshift(chatData);
      }

      // Keep only last 50 chats
      const trimmedHistory = history.slice(0, 50);
      localStorage.setItem("naath_chat_history", JSON.stringify(trimmedHistory));
      sessionStorage.setItem("current_chat_id", currentChatId);
    } catch (e) {
      console.error("Failed to save chat history", e);
    }
  };

  const handleSend = () => {
    scrollToBottom();
    sendMessage();
  };

  const handleNewChat = () => {
    const newChatId = crypto.randomUUID();
    setCurrentChatId(newChatId);
    sessionStorage.setItem("current_chat_id", newChatId);
    sessionStorage.removeItem("loaded_chat");
    
    // Clear messages without reloading page
    window.location.href = window.location.pathname;
  };

  const handleLoadChat = (chatId: string) => {
    try {
      const history = JSON.parse(localStorage.getItem("naath_chat_history") || "[]");
      const chat = history.find((h: any) => h.id === chatId);
      
      if (chat) {
        setCurrentChatId(chatId);
        sessionStorage.setItem("current_chat_id", chatId);
        sessionStorage.setItem("loaded_chat", JSON.stringify(chat));
        window.location.href = window.location.pathname;
      }
    } catch (e) {
      console.error("Failed to load chat", e);
    }
  };

  const handleToggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  return (
    <ChatProvider value={chat}>
      <div class={styles.app}>
        <Sidebar 
          onNewChat={handleNewChat} 
          onLoadChat={handleLoadChat}
          currentChatId={currentChatId}
          isOpen={sidebarOpen}
          onToggle={handleToggleSidebar}
        />
        <div class={styles.mainContent}>
          {slots?.belowHeader}
          <MessageList onScroll={handleScroll} scrollRef={chatRef} />
          {slots?.aboveChat}
          <ChatInput onSend={handleSend} />
        </div>
      </div>
    </ChatProvider>
  );
}
