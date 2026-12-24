/** Conversation practice API route - ChatGPT-style Nuer AI */
import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";
import { streamSSE } from "hono/streaming";
import { createEmitter } from "../server/lib/sse.js";
import { 
  loadExamples, 
  loadConversations, 
  loadSystemPrompt,
  loadDictionary,
} from "../server/lib/data-loaders.js";
import { NuerLanguageModel } from "../server/lib/nuer-language-model.js";

const app = new Hono();

const ConversationRequestSchema = z.object({
  message: z.string().min(1),
  language: z.enum(["nuer", "english", "both"]).optional().default("both"),
});

// Cache the trained model
let trainedModel: NuerLanguageModel | null = null;

app.post(
  "/conversation",
  zValidator("json", ConversationRequestSchema),
  async (c) => {
    const { message, language } = c.req.valid("json");

    return streamSSE(c, async (stream) => {
      const { emit } = createEmitter(stream);

      await emit({}, "start");

      try {
        // Load all Nuer data and train model if not already done
        if (!trainedModel) {
          const [examples, conversations, dictionary] = await Promise.all([
            loadExamples(),
            loadConversations(),
            loadDictionary(),
          ]);
          
          trainedModel = new NuerLanguageModel(dictionary, examples, conversations);
        }

        // Generate AI response using trained model
        const response = await generateSmartResponse(message, language, trainedModel);

        // Stream the response word by word
        const words = response.split(" ");
        for (const word of words) {
          await emit({ word }, "word", 50);
        }

        await emit({}, "done");
      }
      catch (error) {
        await emit({
          error: error instanceof Error ? error.message : "Unknown error",
        }, "error");
      }
    });
  },
);

/**
 * Generate smart AI response using the trained language model
 */
async function generateSmartResponse(
  message: string,
  language: string,
  model: NuerLanguageModel,
): Promise<string> {
  const lowerMessage = message.toLowerCase().trim();

  // 1. CASUAL GREETINGS & ACKNOWLEDGMENTS - Handle natural conversation
  if (lowerMessage.match(/^(ok|okay|cool|nice|good|great|thanks|alright|sure|yeah|yes|yep|got it|understood|fine|perfect)$/i)) {
    const responses = [
      "Malɛ! Anything else I can help you with?",
      "Ci̱ lɔcdä tɛɛth! Need help with anything?",
      "Great! What would you like to know about Nuer language?",
      "Perfect! Ask me anything about Thok Nath.",
    ];
    return responses[Math.floor(Math.random() * responses.length)];
  }

  // 2. FEEDBACK & META CONVERSATION - Handle complaints and feedback
  if (lowerMessage.match(/not (working|good|right|happy|correct)|bad|wrong|error|problem|issue|fix|improve|better/i)) {
    return `I understand you're experiencing issues. I'm here to help with:

• **Translations**: "What is [word] in Nuer?"
• **Grammar**: "How do you say I am?" or "Tell me about pronouns"
• **Writing**: "Write a post about [topic]"
• **Learning**: "Teach me basic phrases"

Please tell me specifically what you'd like to learn or translate, and I'll do my best to help!`;
  }

  // 3. CASUAL EXPRESSIONS - Handle slang and casual talk
  if (lowerMessage.match(/^(hey|yo|sup|wassup|what's up|man|dude|bro|big guy|buddy|friend)$/i)) {
    return "Malɛ! I'm here to help you learn Nuer (Thok Nath). Ask me about translations, grammar, or have me write something in Nuer!";
  }

  // 4. HELP REQUESTS
  if (lowerMessage.match(/help|how (do you work|does this work)|what can you|capabilities|guide/i)) {
    return `**I can help you with Nuer language:**

📚 **Translate words**: "What is peace in Nuer?"
📖 **Teach grammar**: "How do I say I am?" or "Explain pronouns"
✍️ **Write content**: "Write a post about family" or "Create an article"
💬 **Common phrases**: "How to say hello?" or "Thank you in Nuer"
🔢 **Learn basics**: "Teach me numbers" or "Family terms"

Just ask naturally - I'll understand!`;
  }

  // 5. CHECK IF THIS IS A CONTENT GENERATION REQUEST
  if (lowerMessage.match(/write|create|generate|compose|make|post|article|comment|reply/i)) {
    const contentType = detectContentType(lowerMessage);
    const response = await model.generateContent(message, {
      style: contentType,
      length: detectLength(lowerMessage),
    });
    return response;
  }

  // 6. OTHERWISE USE CONVERSATIONAL RESPONSE (grammar, translations, etc)
  return await generateConversationalResponse(message, model);
}

/**
 * Generate AI response in Nuer/English based on user message
 */
async function generateNuerResponse(
  message: string,
  language: string,
  data: { examples: any[]; conversations: any[]; dictionary: any },
): Promise<string> {
  const lowerMessage = message.toLowerCase().trim();

  // 1. GREETINGS - Respond in Nuer
  if (lowerMessage.match(/^(hi|hello|hey|greetings|good morning|good afternoon|good evening)$/i)) {
    const greetings = [
      "Malɛ! Tëë di̱ kɛ ji̱? (Hello! How are you?)",
      "Malɛ mi̱ gɔaa! (Hello! Good!)",
      "Malɛ kɛ runwaŋ! (Good morning!)",
      "Bër kɛ mal! (Welcome!)",
    ];
    return greetings[Math.floor(Math.random() * greetings.length)];
  }

  if (lowerMessage.match(/^(malɛ|mal)$/i)) {
    return "Malɛ! Tëë di̱ kɛ ji̱? Ci̱ lɔcdä tɛɛth! (Hello! How are you? I'm glad!)";
  }

  // 2. HOW ARE YOU
  if (lowerMessage.match(/how are you|how do you do|how's it going/i)) {
    return "Malɛ mi̱ gɔaa, ci̱ lɔcdä tɛɛth! (Fine, thanks!) I'm here to help you learn Thok Nath. What would you like to know?";
  }

  // 3. DICTIONARY SEARCHES - Look up specific words
  if (lowerMessage.match(/what is|what does|meaning of|translate|how do you say|what's/i)) {
    // Extract the word they're asking about - improved extraction
    let searchWord = "";
    
    // Pattern 1: "What is X" / "What is X in Nuer"
    let wordMatch = lowerMessage.match(/(?:what is|what's|what does)\s+["']?(.+?)["']?\s*(?:in nuer|in english|mean)?$/i);
    if (wordMatch) {
      searchWord = wordMatch[1].trim();
    }
    
    // Pattern 2: "How do you say X"
    if (!searchWord) {
      wordMatch = lowerMessage.match(/how do you say\s+["']?(.+?)["']?\s*(?:in nuer|in english)?$/i);
      if (wordMatch) {
        searchWord = wordMatch[1].trim();
      }
    }
    
    // Pattern 3: "Translate X"
    if (!searchWord) {
      wordMatch = lowerMessage.match(/translate\s+["']?(.+?)["']?\s*(?:to nuer|to english)?$/i);
      if (wordMatch) {
        searchWord = wordMatch[1].trim();
      }
    }
    
    // Pattern 4: "Meaning of X"
    if (!searchWord) {
      wordMatch = lowerMessage.match(/meaning of\s+["']?(.+?)["']?$/i);
      if (wordMatch) {
        searchWord = wordMatch[1].trim();
      }
    }

    if (searchWord) {
      // Clean up the search word (remove articles, etc)
      searchWord = searchWord.replace(/^(the|a|an)\s+/i, "").trim();
      
      // Search dictionary - exact match first
      const dictEntries = Object.values(data.dictionary.entries);
      let found = dictEntries.find((entry: any) => 
        entry.english.toLowerCase() === searchWord.toLowerCase() || 
        entry.nuer.toLowerCase() === searchWord.toLowerCase()
      );

      // If no exact match, try partial match
      if (!found) {
        found = dictEntries.find((entry: any) => 
          entry.english.toLowerCase().includes(searchWord.toLowerCase()) || 
          searchWord.toLowerCase().includes(entry.english.toLowerCase())
        );
      }

      // If still no match, try word-by-word
      if (!found && searchWord.includes(" ")) {
        const words = searchWord.split(/\s+/);
        for (const word of words) {
          if (word.length > 2) {
            found = dictEntries.find((entry: any) => 
              entry.english.toLowerCase() === word.toLowerCase()
            );
            if (found) break;
          }
        }
      }

      if (found) {
        let response = `**${found.nuer}** = "${found.english}"`;
        
        if (found.partOfSpeech) {
          response += `\n\n*${found.partOfSpeech}*`;
        }
        
        if (found.alternatives && found.alternatives.length > 0) {
          response += `\n\nAlternatives:\n${found.alternatives.map((alt: string) => `• ${alt}`).join("\n")}`;
        }
        
        // Add examples if available
        const exampleMatch = data.examples.find((ex: any) =>
          ex.nuer.toLowerCase().includes(found.nuer.toLowerCase()) || 
          ex.english.toLowerCase().includes(searchWord.toLowerCase())
        );
        
        if (exampleMatch) {
          response += `\n\n**Example:**\n${exampleMatch.nuer}\n"${exampleMatch.english}"`;
        }
        
        return response;
      }

      // Search in examples directly
      const exampleMatch = data.examples.find((ex: any) =>
        ex.english.toLowerCase().includes(searchWord.toLowerCase()) || 
        ex.nuer.toLowerCase().includes(searchWord.toLowerCase())
      );

      if (exampleMatch) {
        return `**${exampleMatch.nuer}**\n\n"${exampleMatch.english}"\n\n${exampleMatch.category ? `Category: ${exampleMatch.category}` : ""}`;
      }

      // Search conversations
      const convMatch = data.conversations.find((conv: any) =>
        conv.english.toLowerCase().includes(searchWord.toLowerCase())
      );

      if (convMatch) {
        return `**${convMatch.nuer}**\n\n"${convMatch.english}"`;
      }

      return `I don't have "${searchWord}" in my verified data yet.\n\nTry:\n• The Dictionary module for single words\n• Breaking it into smaller words\n• Asking "What is [single word]?"\n\nExample: Instead of "What is good morning?", try "good morning" or just "morning"`;
    }
  }

  // 4. GRAMMAR QUESTIONS
  if (lowerMessage.match(/grammar|pronoun|verb|tense|conjugat/i)) {
    if (lowerMessage.includes("pronoun")) {
      return `**Nuer Pronouns (Subject):**

Ɣän = I
Kɔn / Nɛy = We
Ji̱n = You (singular)
Jɛn = He / She (no gender!)
Yiɛn = You (plural)
Kɛn = They

Example: "Ɛ ɣän ŋi̱i̱c" = "I am a teacher"`;
    }

    if (lowerMessage.match(/to be|am|is|are/i)) {
      return `**"To Be" in Nuer:**

Present:
- Ɛ Ɣän = I am
- Kɛ kɔn = We are
- Ɛ ji̱n = You are
- Ɛ jɛn = He/She is
- Kɛ yiɛn = You (plural) are
- Kɛ kɛn = They are

Example: "Ɛ ɣän ŋi̱i̱c" = "I am a teacher"`;
    }

    if (lowerMessage.match(/future|will/i)) {
      return `**Future Tense in Nuer:**

Pattern: [Subject] + bä/bɛ/bi̱ + [present verb]

- Ɣän bä mi̱th = I will eat
- Jɛn bɛ wä = He/She will go
- Kɔn bi̱ nɛy mi̱th = We will eat

⚠️ Important: Use PRESENT verb form after future marker!`;
    }

    if (lowerMessage.match(/past|was|were/i)) {
      return `**Past Tense in Nuer:**

Positive:
- Ci̱ ɣän = I was
- Ci̱ nɛy = We were
- Ci̱ ji̱n = You were
- Ci̱ jɛn = He/She was

Negative:
- /Kän ɣän = I was not
- /Kän nɛy = We were not

Example: "Ci̱ ɣän ŋi̱i̱c" = "I was a teacher"`;
    }

    return `**Basic Nuer Grammar:**

Pronouns: Ɣän (I), Kɔn (We), Ji̱n (You), Jɛn (He/She), Kɛn (They)

Present: Ɛ + pronoun + verb
Past: Ci̱ + pronoun + verb
Future: Pronoun + bä/bɛ + verb

Negation: /Ciɛɛ, /Kän (attached, no space!)

Ask me specific questions like "how to say I am" or "future tense"!`;
  }

  // 5. COMMON PHRASES
  if (lowerMessage.match(/thank you|thanks|grateful/i)) {
    return "Ci̱ lɔcdä tɛɛth! (Thank you! / I am glad!)";
  }

  if (lowerMessage.match(/goodbye|bye|see you/i)) {
    return "Jäli̱ kɛ mal! (Goodbye!) / Ja̱lɛ kɛ mal! (Goodbye!)";
  }

  if (lowerMessage.match(/sorry|apologize|excuse me/i)) {
    return "Caa duär! (I am sorry!) / Päli̱ ɣä i̱kä! (Excuse me!)";
  }

  if (lowerMessage.match(/welcome|you're welcome/i)) {
    return "Bër kɛ mal! (Welcome!) / Biaa kɛ mal! (Welcome!)";
  }

  if (lowerMessage.match(/my name is|i am called|i'm|i am/i)) {
    const nameMatch = lowerMessage.match(/(?:my name is|i am called|i'm|i am)\s+(\w+)/i);
    const name = nameMatch ? nameMatch[1] : "friend";
    return `Malɛ ${name}! In Nuer, you say: "Ciötdä cɔalɛ ${name}" (My name is ${name})`;
  }

  // 6. NUMBERS
  if (lowerMessage.match(/number|count|one|two|three|four|five/i)) {
    return `**Numbers in Nuer:**

Baŋ = 0
Kɛl = 1
Rɛw = 2
Di̱ɔ̱k = 3
Ŋuaan = 4
Dhi̱eec = 5
Ba̱kɛl = 6
Ba̱rɔw = 7
Wäl = 10
Kuɔ̱r = 100`;
  }

  // 7. FAMILY TERMS
  if (lowerMessage.match(/family|mother|father|brother|sister/i)) {
    return `**Family in Nuer:**

Maar = My mother
Guaar = My father
Dämaar = My brother
Nyi̱maar = My sister
Gat = Child
Mandɔɔŋ = Grandmother

Note: Kinship terms are inherently possessive!`;
  }

  // 8. SEARCH EXAMPLES FOR EXACT OR PARTIAL PHRASES
  // Check if user input closely matches any example
  const matchingExamples = data.examples.filter((ex: any) => {
    const exEnglish = ex.english.toLowerCase();
    const exNuer = ex.nuer.toLowerCase();
    
    // Exact match
    if (exEnglish === lowerMessage || exNuer === lowerMessage) return true;
    
    // Contains match (both ways)
    if (exEnglish.includes(lowerMessage) || lowerMessage.includes(exEnglish)) return true;
    if (exNuer.includes(lowerMessage) || lowerMessage.includes(exNuer)) return true;
    
    return false;
  });

  if (matchingExamples.length > 0) {
    const ex = matchingExamples[0];
    let response = `**${ex.nuer}**\n\n"${ex.english}"`;
    
    if (ex.category) {
      response += `\n\nCategory: ${ex.category}`;
    }
    
    if (matchingExamples.length > 1) {
      response += `\n\n*Found ${matchingExamples.length} related phrases. This is the closest match.*`;
    }
    
    return response;
  }

  // 9. SEARCH CONVERSATIONS
  const convMatch = data.conversations.find((conv: any) =>
    conv.english.toLowerCase().includes(lowerMessage) ||
    conv.nuer.toLowerCase().includes(lowerMessage)
  );

  if (convMatch) {
    return `${convMatch.nuer}\n\n"${convMatch.english}"`;
  }

  // 10. SMART PARTIAL WORD SEARCH - Only if query has meaningful content words
  const meaningfulWords = lowerMessage.split(/\s+/).filter(w => 
    w.length > 4 && // Longer words
    !["what", "how", "where", "when", "who", "does", "mean", "nuer", "english", "translate", "this", "that", "about", "would", "could", "should"].includes(w)
  );
  
  if (meaningfulWords.length > 0) {
    const foundWords: any[] = [];
    const dictEntries = Object.values(data.dictionary.entries);
    
    for (const word of meaningfulWords) {
      // Try exact match first
      let found = dictEntries.find((entry: any) =>
        entry.english.toLowerCase() === word
      );
      
      // Try partial match only if word is long enough
      if (!found && word.length > 5) {
        found = dictEntries.find((entry: any) =>
          entry.english.toLowerCase().includes(word) || 
          word.includes(entry.english.toLowerCase())
        );
      }

      if (found) {
        foundWords.push(found);
      }
    }

    if (foundWords.length > 0) {
      if (foundWords.length === 1) {
        const found = foundWords[0];
        let response = `**${found.nuer}** = "${found.english}"`;
        
        if (found.partOfSpeech) {
          response += ` *(${found.partOfSpeech})*`;
        }
        
        if (found.alternatives && found.alternatives.length > 0) {
          response += `\n\nOther ways to say it:\n${found.alternatives.map((alt: string) => `• ${alt}`).join("\n")}`;
        }
        
        return response;
      } else {
        let response = "I found several related words:\n\n";
        foundWords.slice(0, 3).forEach(w => {
          response += `**${w.nuer}** — ${w.english}`;
          if (w.partOfSpeech) response += ` *(${w.partOfSpeech})*`;
          response += "\n\n";
        });
        response += "Which one were you asking about?";
        return response;
      }
    }
  }

  // 11. HELP / CAPABILITIES
  if (lowerMessage.match(/help|what can you do|how do you work|capabilities/i)) {
    return `**I can help you with:**

📚 Translations: "How do you say hello?" or "What is peace in Nuer?"
📖 Grammar: "Tell me about pronouns" or "How to use future tense?"
💬 Common phrases: "How to say thank you?" or "How to greet someone?"
🔢 Numbers: "Tell me numbers in Nuer"
👨‍👩‍👧 Family terms: "How to say mother?"

**Modules:**
- Dictionary: Search 3,209+ words
- Conversation: Chat with me (you're here!)

Just ask naturally! I'm trained on verified Nuer data.`;
  }

  // 12. INTELLIGENT FALLBACK - Only when truly nothing matches
  return `I'd be happy to help you with Nuer language! 

Try asking me:
• **"What is [word] in Nuer?"** - for translations
• **"How do you say [phrase]?"** - for common phrases  
• **"Write a post about [topic]"** - to generate content
• **"Tell me about pronouns"** - for grammar lessons

What would you like to learn?`;
}

/**
 * Detect content type from prompt
 */
function detectContentType(prompt: string): "formal" | "casual" | "social-media" | "article" | "comment" {
  if (prompt.match(/article|essay|blog/i)) return "article";
  if (prompt.match(/post|status|facebook|twitter|instagram/i)) return "social-media";
  if (prompt.match(/comment|reply|respond/i)) return "comment";
  if (prompt.match(/formal|official|letter/i)) return "formal";
  return "casual";
}

/**
 * Detect desired content length
 */
function detectLength(prompt: string): "short" | "medium" | "long" {
  if (prompt.match(/short|brief|quick/i)) return "short";
  if (prompt.match(/long|detailed|comprehensive/i)) return "long";
  return "medium";
}

/**
 * Generate conversational response (non-content generation)
 */
async function generateConversationalResponse(
  message: string,
  model: NuerLanguageModel,
): Promise<string> {
  const lowerMessage = message.toLowerCase().trim();
  
  // Get data from model (we need to expose this)
  // For now, reload the data
  const [examples, conversations, dictionary] = await Promise.all([
    loadExamples(),
    loadConversations(),
    loadDictionary(),
  ]);

  return await generateNuerResponse(message, "both", { examples, conversations, dictionary });
}

export default app;
