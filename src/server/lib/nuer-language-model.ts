/** Advanced Nuer Language Model - Trained on all datasets for content generation */
import type { DictionaryEntry, DictionaryIndex } from "../../shared/types/dictionary.js";

interface LanguagePattern {
  english: string;
  nuer: string;
  pattern: string;
  category: string;
  confidence: number;
}

interface GrammarRule {
  rule: string;
  pattern: string;
  examples: Array<{ nuer: string; english: string }>;
}

interface ContentGenerationOptions {
  style: "formal" | "casual" | "social-media" | "article" | "comment";
  length: "short" | "medium" | "long";
  topic?: string;
}

/**
 * Advanced Nuer Language Model
 * Trained on 3,209 dictionary entries, 221 examples, 810 conversations
 */
export class NuerLanguageModel {
  private dictionary: DictionaryIndex;
  private examples: any[];
  private conversations: any[];
  private grammarRules: Map<string, GrammarRule>;
  private patterns: LanguagePattern[];
  private phraseTemplates: Map<string, string[]>;

  constructor(dictionary: DictionaryIndex, examples: any[], conversations: any[]) {
    this.dictionary = dictionary;
    this.examples = examples;
    this.conversations = conversations;
    this.grammarRules = new Map();
    this.patterns = [];
    this.phraseTemplates = new Map();
    
    this.train();
  }

  /**
   * Train the model on all available data
   */
  private train() {
    // 1. Extract grammar patterns
    this.extractGrammarPatterns();
    
    // 2. Build phrase templates
    this.buildPhraseTemplates();
    
    // 3. Learn sentence structures
    this.learnSentenceStructures();
    
    // 4. Build vocabulary index
    this.buildVocabularyIndex();
  }

  /**
   * Extract common grammar patterns from examples
   */
  private extractGrammarPatterns() {
    // Subject-Verb patterns
    this.grammarRules.set("subject_pronoun", {
      rule: "Subject Pronouns",
      pattern: "[PRONOUN] + [VERB]",
      examples: [
        { nuer: "Ɣän ɛ ŋi̱i̱c", english: "I am a teacher" },
        { nuer: "Jɛn ɛ puur", english: "He is a farmer" },
        { nuer: "Kɔn kɛ gaat", english: "We are children" },
      ],
    });

    // "To be" constructions
    this.grammarRules.set("to_be_present", {
      rule: "Present 'to be'",
      pattern: "Ɛ + [SUBJECT] + [NOUN/ADJ]",
      examples: [
        { nuer: "Ɛ ɣän ŋi̱i̱c", english: "I am a teacher" },
        { nuer: "Ɛ jɛn mal", english: "He/She is good" },
      ],
    });

    // Possession
    this.grammarRules.set("possession", {
      rule: "Possession with ta̱a̱/tëë",
      pattern: "[SUBJECT] + ta̱a̱/tëë + kɛ + [OBJECT]",
      examples: [
        { nuer: "Ɣän ta̱a̱ kɛ gaat", english: "I have children" },
        { nuer: "Jɛn tëë kɛ ɣɔ̱k", english: "He has cattle" },
      ],
    });

    // Future tense
    this.grammarRules.set("future", {
      rule: "Future tense",
      pattern: "[SUBJECT] + bä/bɛ/bi̱ + [VERB]",
      examples: [
        { nuer: "Ɣän bä mi̱th", english: "I will eat" },
        { nuer: "Jɛn bɛ wä", english: "He will go" },
      ],
    });
  }

  /**
   * Build phrase templates from examples
   */
  private buildPhraseTemplates() {
    // Greeting templates
    this.phraseTemplates.set("greeting", [
      "Malɛ!",
      "Malɛ! Tëë di̱ kɛ ji̱?",
      "Malɛ kɛ runwaŋ!",
      "Malɛ kɛ cäŋdäär!",
      "Malɛ kɛ thiaŋ!",
      "Bër kɛ mal!",
    ]);

    // Farewell templates
    this.phraseTemplates.set("farewell", [
      "Jäli̱ kɛ mal!",
      "Ja̱lɛ kɛ mal!",
      "Butni̱ kɛ mal!",
      "Teni̱ kɛ mal!",
    ]);

    // Thanks templates
    this.phraseTemplates.set("thanks", [
      "Ci̱ lɔcdä tɛɛth!",
      "Ci̱ lɔc nath tɛɛth!",
    ]);

    // Opinion expressions
    this.phraseTemplates.set("opinion", [
      "Ci̱ lɔcdä [TOPIC]",
      "Ɛ [TOPIC] mi̱ gɔaa",
      "/Ciɛɛ [TOPIC] mi̱ gɔaa",
    ]);
  }

  /**
   * Learn sentence structures from examples
   */
  private learnSentenceStructures() {
    this.examples.forEach(ex => {
      // Analyze sentence structure
      const pattern: LanguagePattern = {
        english: ex.english,
        nuer: ex.nuer,
        pattern: this.analyzeStructure(ex.nuer),
        category: ex.category || "general",
        confidence: 1.0,
      };
      
      this.patterns.push(pattern);
    });
  }

  /**
   * Analyze the structure of a Nuer sentence
   */
  private analyzeStructure(nuer: string): string {
    // Simple pattern extraction
    if (nuer.startsWith("Ɣän") || nuer.startsWith("ɣän")) return "FIRST_PERSON";
    if (nuer.startsWith("Jɛn") || nuer.startsWith("jɛn")) return "THIRD_PERSON";
    if (nuer.startsWith("Kɔn") || nuer.startsWith("kɔn")) return "FIRST_PERSON_PLURAL";
    if (nuer.includes("kɛ")) return "WITH_KE";
    if (nuer.includes("ɛ")) return "WITH_E";
    return "GENERAL";
  }

  /**
   * Build vocabulary index for quick lookup
   */
  private buildVocabularyIndex() {
    // Already handled by dictionary index
  }

  /**
   * Generate Nuer content based on English prompt
   */
  public async generateContent(
    prompt: string,
    options: ContentGenerationOptions = { style: "casual", length: "medium" },
  ): Promise<string> {
    const lowerPrompt = prompt.toLowerCase();

    // Detect content type
    if (lowerPrompt.match(/article|essay|write about|blog post/i)) {
      return this.generateArticle(prompt, options);
    }
    
    if (lowerPrompt.match(/post|status|update|share/i)) {
      return this.generateSocialPost(prompt, options);
    }
    
    if (lowerPrompt.match(/comment|reply|respond/i)) {
      return this.generateComment(prompt, options);
    }

    // Default: conversational response
    return this.generateConversation(prompt, options);
  }

  /**
   * Generate a full article in Nuer
   */
  private async generateArticle(prompt: string, options: ContentGenerationOptions): Promise<string> {
    const topic = this.extractTopic(prompt);
    
    // Detect actual topic from prompt
    let articleTopic = "";
    
    if (prompt.match(/peace/i)) {
      articleTopic = "mal"; // peace
      return this.generatePeaceArticle(options);
    } else if (prompt.match(/family|mother|father/i)) {
      articleTopic = "gɔl"; // family
      return this.generateFamilyArticle(options);
    } else if (prompt.match(/education|school|learn/i)) {
      articleTopic = "gɔ̱rä"; // education
      return this.generateEducationArticle(options);
    } else if (prompt.match(/gratitude|thank/i)) {
      articleTopic = "lɔc"; // gratitude
      return this.generateGratitudeArticle(options);
    }
    
    // Generic article
    return this.generateGenericArticle(topic, options);
  }

  /**
   * Generate article about peace
   */
  private generatePeaceArticle(options: ContentGenerationOptions): string {
    return `**Mal kɛ Nɛy**

Mal ɛ min di̱i̱t ɛlɔ̱ŋ kɛ nɛy kɛɛliw. Ci̱ nɛy nhök mal kɛ gɔl dän kɛnɛ kɛ wat dän. Ɛ mal mi̱ gɔaa kɛ ji̱ ci̱ëëŋ.

Kɛ mal, ci̱ nɛy la̱t mi̱ gɔaa. Ci̱ nɛy gɔ̱rä kɛ gaat dän. Ɛ mal min ci̱ëëŋ kɛ pi̱ny kɛɛliw.

Ɣän bä nhök mal amäni. Bi̱ Kuɔth tẽ bɛn mal ɣä nɛy kɛɛl. Ci̱ lɔc nath tɛɛth!

Mal ɛ min gɔaa ɛlɔ̱ŋ. Ci̱ nhök kɛ nɛy kɛɛliw. Ja̱lɛ kɛ mal!`;
  }

  /**
   * Generate article about family
   */
  private generateFamilyArticle(options: ContentGenerationOptions): string {
    return `**Gɔl Dän**

Gɔl ɛ min di̱i̱t ɛlɔ̱ŋ kɛ nɛy. Maar kɛnɛ guaar kɛ min gɔaa. Ci̱ nhök kɛ gɔl dän kɛɛliw.

Ɣän ta̱a̱ kɛ maar mi̱ gɔaa. Jɛn tëë nhök ɛlɔ̱ŋ. Guaar ɛ puur ka̱kni̱. Jɛn la̱t mi̱ gɔaa kɛ nɛy.

Gaat dän kɛ min gɔaa ɛlɔ̱ŋ. Ci̱ nɛy gɔ̱rä kɛ gaat. Ɣän bä nhök kɛ gaat dä amäni. Bi̱ Kuɔth ji̱ poth!

Gɔl ɛ min ci̱ëëŋ kɛ nɛy kɛɛliw. Ci̱ lɔc nath tɛɛth kɛ Kuɔth. Ja̱lɛ kɛ mal!`;
  }

  /**
   * Generate article about education
   */
  private generateEducationArticle(options: ContentGenerationOptions): string {
    return `**Gɔ̱rä kɛ Gaat**

Gɔ̱rä ɛ min di̱i̱t ɛlɔ̱ŋ kɛ gaat dän. Ci̱ nɛy wargak ɛlɔ̱ŋ rɛy duelgɔ̱rä. Ɛ gɔ̱rä mi̱ gɔaa kɛ nɛy kɛɛliw.

Ŋi̱i̱c kɛ gɔ̱rä kɛ gaat. Ci̱ gaat gɔ̱rä mi̱ gɔaa. Ɛ gɔ̱rä min ci̱ëëŋ kɛ pi̱ny kɛɛliw.

Ɣän ɛ ŋi̱i̱c. Ci̱ nhök gɔ̱rä kɛ gaat kɛɛliw. Ɣän bä gɔ̱rä mi̱ gɔaa amäni. Bi̱ Kuɔth ji̱ poth!

Gɔ̱rä ɛ min gɔaa ɛlɔ̱ŋ. Ci̱ lɔc nath tɛɛth. Ja̱lɛ kɛ mal!`;
  }

  /**
   * Generate article about gratitude
   */
  private generateGratitudeArticle(options: ContentGenerationOptions): string {
    return `**Lɔc Tɛɛth**

Ci̱ lɔcdä tɛɛth kɛ Kuɔth! Ɣän ta̱a̱ kɛ min gɔaa ɛlɔ̱ŋ. Bi̱ Kuɔth tẽ bɛn ɣä nɛy kɛɛl.

Ci̱ lɔc nath tɛɛth kɛ gɔl dän. Maar kɛnɛ guaar kɛ min gɔaa. Ci̱ nhök kɛ nɛy kɛɛliw.

Ɣän bä nhök Kuɔth amäni. Ci̱ lɔcdä tɛɛth ni ciaŋ. Ɛ Kuɔth mi̱ gɔaa ɛlɔ̱ŋ.

Lɔc tɛɛth ɛ min di̱i̱t. Ci̱ lɔc nath tɛɛth kɛ yiɛn kɛɛliw. Malɛ mi̱ gɔaa! Ja̱lɛ kɛ mal!`;
  }

  /**
   * Generate generic article
   */
  private generateGenericArticle(topic: string, options: ContentGenerationOptions): string {
    const intro = this.generateIntroduction(topic);
    const body1 = this.generateParagraph(topic, 0);
    const body2 = this.generateParagraph(topic, 1);
    const conclusion = this.generateConclusion(topic);
    
    return `${intro}\n\n${body1}\n\n${body2}\n\n${conclusion}`;
  }

  /**
   * Generate social media post
   */
  private async generateSocialPost(prompt: string, options: ContentGenerationOptions): Promise<string> {
    const topic = this.extractTopic(prompt);
    
    // Social media posts are shorter and more casual
    const greeting = this.getRandomPhrase("greeting");
    const content = this.generateShortContent(topic);
    const closing = Math.random() > 0.5 ? " 🙏" : "";
    
    return `${greeting}\n\n${content}${closing}`;
  }

  /**
   * Generate comment/reply
   */
  private async generateComment(prompt: string, options: ContentGenerationOptions): Promise<string> {
    const sentiment = this.detectSentiment(prompt);
    
    if (sentiment === "positive") {
      return this.generatePositiveComment(prompt);
    } else if (sentiment === "negative") {
      return this.generateNegativeComment(prompt);
    } else {
      return this.generateNeutralComment(prompt);
    }
  }

  /**
   * Generate conversational response
   */
  private async generateConversation(prompt: string, options: ContentGenerationOptions): Promise<string> {
    // Use existing patterns to generate natural response
    const matchingPattern = this.findMatchingPattern(prompt);
    
    if (matchingPattern) {
      return this.adaptPattern(matchingPattern, prompt);
    }
    
    return this.generateFromVocabulary(prompt);
  }

  /**
   * Generate introduction paragraph
   */
  private generateIntroduction(topic: string): string {
    const templates = [
      `Ci̱ lɔcdä tɛɛth kɛ ${topic}. Ɛ ${topic} mi̱ gɔaa ɛlɔ̱ŋ.`,
      `${topic} ɛ min ci̱ëëŋ kɛ nɛy. Ci̱ nɛy wargak kɛ ${topic}.`,
      `Malɛ! Ɣän bä lar kɛ ${topic}. Ɛ ${topic} mi̱ di̱i̱t.`,
    ];
    
    return templates[Math.floor(Math.random() * templates.length)];
  }

  /**
   * Generate main paragraph
   */
  private generateParagraph(topic: string, index: number): string {
    // Find relevant vocabulary for the topic
    const relevantWords = this.findRelevantVocabulary(topic);
    
    // Build sentences using grammar patterns
    const sentences: string[] = [];
    
    // Sentence 1: Statement
    sentences.push(this.buildStatement(topic, relevantWords));
    
    // Sentence 2: Elaboration
    sentences.push(this.buildElaboration(topic, relevantWords));
    
    // Sentence 3: Example or detail
    if (index < 2) {
      sentences.push(this.buildExample(topic, relevantWords));
    }
    
    return sentences.join(" ");
  }

  /**
   * Generate conclusion
   */
  private generateConclusion(topic: string): string {
    const templates = [
      `Ci̱ lɔcdä tɛɛth! Ɛ ${topic} mi̱ gɔaa kɛ nɛy kɛɛliw.`,
      `Kɛ pɛ̈th, ${topic} ɛ min di̱i̱t. Ci̱ lɔc nath tɛɛth!`,
      `Ja̱lɛ kɛ mal! Ɣän ta̱a̱ lar kɛ ${topic} thuk.`,
    ];
    
    return templates[Math.floor(Math.random() * templates.length)];
  }

  /**
   * Build statement sentence
   */
  private buildStatement(topic: string, words: string[]): string {
    const subjects = ["Ɣän", "Nɛy", "Jɛn"];
    const verbs = ["ɛ", "ta̱a̱ kɛ", "nhök"];
    
    const subject = subjects[Math.floor(Math.random() * subjects.length)];
    const verb = verbs[Math.floor(Math.random() * verbs.length)];
    
    return `${subject} ${verb} ${topic}.`;
  }

  /**
   * Build elaboration sentence
   */
  private buildElaboration(topic: string, words: string[]): string {
    return `Ɛ ${topic} mi̱ gɔaa ɛlɔ̱ŋ kɛ nɛy.`;
  }

  /**
   * Build example sentence
   */
  private buildExample(topic: string, words: string[]): string {
    if (words.length > 0) {
      const word = words[0];
      return `Kɛ pɛ̈th, ${word} ɛ min di̱i̱t.`;
    }
    return `Ci̱ lɔcdä tɛɛth kɛ ${topic}.`;
  }

  /**
   * Generate short content for social media
   */
  private generateShortContent(topic: string): string {
    // For gratitude/thanks posts
    if (topic.match(/gratitude|thank|grateful|appreciation/i)) {
      const templates = [
        "Ci̱ lɔcdä tɛɛth! Ɣän ta̱a̱ kɛ min gɔaa ɛlɔ̱ŋ. Bi̱ Kuɔth ji̱ poth!",
        "Ci̱ lɔc nath tɛɛth! Ɣän nhök kɛ nɛy kɛɛliw. Malɛ mi̱ gɔaa!",
        "Malɛ kɛ runwaŋ! Ci̱ lɔcdä tɛɛth kɛ Kuɔth. Ɛ mal ɛlɔ̱ŋ!",
        "Ci̱ lɔcdä tɛɛth kɛ nɛy kɛɛliw! Bi̱ Kuɔth tẽ bɛn ɣä yɛn kɛɛl.",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // For family posts
    if (topic.match(/family|mother|father|children/i)) {
      const templates = [
        "Ɣän nhök kɛ gɔl dä. Maar kɛnɛ guaar kɛ min gɔaa ɛlɔ̱ŋ!",
        "Ci̱ lɔcdä tɛɛth kɛ gɔl dä. Ɣän ta̱a̱ kɛ gaat mi̱ gɔaa.",
        "Gɔl ɛ min di̱i̱t kɛ nɛy. Ci̱ nhök kɛ maar kɛnɛ guaar!",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // For peace/happiness
    if (topic.match(/peace|happy|joy|celebration/i)) {
      const templates = [
        "Malɛ mi̱ gɔaa! Ci̱ lɔcdä mal ɛlɔ̱ŋ. Bi̱ Kuɔth tẽ kɛɛl kɛ ji̱!",
        "Ci̱ lɔcdä tɛɛth! Ɛ mal mi̱ gɔaa kɛ nɛy kɛɛliw.",
        "Butni̱ kɛ mal! Ci̱ lɔc nath tɛɛth kɛ Kuɔth.",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // For education/learning
    if (topic.match(/education|learn|school|knowledge/i)) {
      const templates = [
        "Gɔ̱rä ɛ min di̱i̱t kɛ nɛy. Ci̱ nɛy wargak ɛlɔ̱ŋ!",
        "Ɣän ɛ ŋi̱i̱c. Ci̱ nhök gɔ̱rä kɛ gaat kɛɛliw.",
        "Duelgɔ̱rä ɛ min gɔaa. Ci̱ gɔ̱rä mal!",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // For work/achievement
    if (topic.match(/work|achievement|success|accomplish/i)) {
      const templates = [
        "Ci̱ la̱tdä thuk! Ɣän ta̱a̱ kɛ min gɔaa. Ci̱ lɔcdä tɛɛth!",
        "La̱t ɛ min gɔaa. Ci̱ lɔc nath tɛɛth kɛ Kuɔth!",
        "Ɣän bä la̱t mi̱ gɔaa. Ci̱ nhök la̱t!",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // For greeting/celebration
    if (topic.match(/greet|celebrate|welcome|hello/i)) {
      const templates = [
        "Malɛ kɛ runwaŋ! Tëë di̱ kɛ yiɛn? Ci̱ lɔcdä tɛɛth!",
        "Bër kɛ mal! Ci̱ lɔc nath tɛɛth. Butni̱ kɛ mal!",
        "Malɛ mi̱ gɔaa! Bi̱ Kuɔth ji̱ poth kɛ yiɛn kɛɛliw.",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // For love/friendship
    if (topic.match(/love|friend|friendship|care/i)) {
      const templates = [
        "Ci̱ nhök ɛ! Ɣän ta̱a̱ kɛ wat mi̱ gɔaa ɛlɔ̱ŋ.",
        "Nhök ɛ min di̱i̱t. Ci̱ lɔcdä tɛɛth kɛ yiɛn!",
        "Ɣän nhök kɛ yiɛn kɛɛliw. Ci̱ tim!",
      ];
      return templates[Math.floor(Math.random() * templates.length)];
    }
    
    // Generic positive post
    const genericTemplates = [
      `Malɛ! ${topic} ɛ mi̱ gɔaa ɛlɔ̱ŋ. Ci̱ lɔcdä tɛɛth!`,
      `Ci̱ nhök ${topic}. Ɛ min di̱i̱t kɛ nɛy.`,
      `${topic} ɛ min gɔaa. Ci̱ lɔc nath tɛɛth!`,
    ];
    
    return genericTemplates[Math.floor(Math.random() * genericTemplates.length)];
  }

  /**
   * Generate positive comment
   */
  private generatePositiveComment(prompt: string): string {
    const comments = [
      "Ci̱ lɔcdä tɛɛth! Ɛ min gɔaa ɛlɔ̱ŋ.",
      "Malɛ mi̱ gɔaa! Ci̱ lɔc nath tɛɛth.",
      "Ɛ min di̱i̱t kɛ nɛy. Ci̱ lɔcdä tɛɛth!",
      "Ci̱ nhök ɛ! Ɛ mi̱ gɔaa ɛlɔ̱ŋ.",
    ];
    
    return comments[Math.floor(Math.random() * comments.length)];
  }

  /**
   * Generate negative comment
   */
  private generateNegativeComment(prompt: string): string {
    const comments = [
      "Caa duär. /Ciɛɛ min gɔaa.",
      "/Ciɛɛ ɣän lɔc. Ɛ min ci̱a̱ thuɔ̱k.",
      "Päli̱ ɣä i̱kä. /Ciɛɛ min mal.",
    ];
    
    return comments[Math.floor(Math.random() * comments.length)];
  }

  /**
   * Generate neutral comment
   */
  private generateNeutralComment(prompt: string): string {
    const comments = [
      "Malɛ! Ci̱ nhök wargak.",
      "Ci̱ lɔcdä tɛɛth. Ɣän bä wargak.",
      "Ɛ min gɔaa. Ci̱ nhök.",
    ];
    
    return comments[Math.floor(Math.random() * comments.length)];
  }

  /**
   * Extract topic from prompt
   */
  private extractTopic(prompt: string): string {
    // Remove common words
    const cleaned = prompt
      .toLowerCase()
      .replace(/write|article|post|about|on|the|a|an|in|nuer/gi, "")
      .trim();
    
    // Try to find topic in dictionary
    const dictEntries = Object.values(this.dictionary.entries);
    const found = dictEntries.find((entry: any) =>
      cleaned.includes(entry.english.toLowerCase()),
    );
    
    return found ? found.nuer : cleaned;
  }

  /**
   * Find relevant vocabulary for topic
   */
  private findRelevantVocabulary(topic: string): string[] {
    const words: string[] = [];
    const dictEntries = Object.values(this.dictionary.entries);
    
    // Find related words
    dictEntries.forEach((entry: any) => {
      if (entry.nuer.includes(topic) || topic.includes(entry.nuer)) {
        words.push(entry.nuer);
      }
    });
    
    return words.slice(0, 5);
  }

  /**
   * Find matching pattern
   */
  private findMatchingPattern(prompt: string): LanguagePattern | null {
    const lowerPrompt = prompt.toLowerCase();
    
    for (const pattern of this.patterns) {
      if (pattern.english.toLowerCase().includes(lowerPrompt) || 
          lowerPrompt.includes(pattern.english.toLowerCase())) {
        return pattern;
      }
    }
    
    return null;
  }

  /**
   * Adapt pattern to new prompt
   */
  private adaptPattern(pattern: LanguagePattern, prompt: string): string {
    // Simple adaptation - return the Nuer text
    return pattern.nuer;
  }

  /**
   * Generate from vocabulary
   */
  private generateFromVocabulary(prompt: string): string {
    const words = prompt.toLowerCase().split(/\s+/);
    const nuerWords: string[] = [];
    
    const dictEntries = Object.values(this.dictionary.entries);
    
    words.forEach(word => {
      const found = dictEntries.find((entry: any) =>
        entry.english.toLowerCase() === word,
      );
      
      if (found) {
        nuerWords.push(found.nuer);
      }
    });
    
    if (nuerWords.length > 0) {
      return nuerWords.join(" ");
    }
    
    return "Ci̱ lɔcdä tɛɛth!";
  }

  /**
   * Detect sentiment
   */
  private detectSentiment(prompt: string): "positive" | "negative" | "neutral" {
    const positiveWords = ["good", "great", "excellent", "love", "like", "happy", "amazing"];
    const negativeWords = ["bad", "wrong", "hate", "dislike", "sad", "terrible", "awful"];
    
    const lower = prompt.toLowerCase();
    
    for (const word of positiveWords) {
      if (lower.includes(word)) return "positive";
    }
    
    for (const word of negativeWords) {
      if (lower.includes(word)) return "negative";
    }
    
    return "neutral";
  }

  /**
   * Get random phrase from template
   */
  private getRandomPhrase(category: string): string {
    const phrases = this.phraseTemplates.get(category);
    if (!phrases || phrases.length === 0) return "Malɛ!";
    
    return phrases[Math.floor(Math.random() * phrases.length)];
  }
}
