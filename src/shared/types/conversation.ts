/** Conversation types for AI chat practice */

export interface ConversationMessage {
  role: "user" | "assistant";
  content: string;
  language: "nuer" | "english" | "both";
  timestamp: number;
}

export interface ConversationContext {
  messages: ConversationMessage[];
  systemPrompt: string;
  userPreferences: {
    responseLanguage: "nuer" | "english" | "both";
    showTranslations: boolean;
  };
}

export interface AIResponse {
  content: string;
  language: "nuer" | "english" | "both";
  sourceUsed?: string;
  confidence?: number;
}
