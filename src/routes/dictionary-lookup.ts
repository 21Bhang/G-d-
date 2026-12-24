/** Dictionary lookup API route */
import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";
import { streamSSE } from "hono/streaming";
import { createEmitter } from "../server/lib/sse.js";
import { searchDictionary } from "../server/lib/dictionary.js";

const app = new Hono();

const DictionaryRequestSchema = z.object({
  word: z.string().min(1),
});

app.post(
  "/dictionary",
  zValidator("json", DictionaryRequestSchema),
  async (c) => {
    const { word } = c.req.valid("json");

    return streamSSE(c, async (stream) => {
      const { emit } = createEmitter(stream);

      await emit({}, "start");

      try {
        // Search dictionary
        const results = await searchDictionary(word);

        if (results.length === 0) {
          // No results found
          await emit({
            message: `No results found for "${word}".`,
            hint: "Try searching for single words like 'peace', 'hello', 'family'. For full sentences, use the Conversation module!",
          }, "not_found");
        }
        else {
          // Stream results one by one
          for (const result of results) {
            await emit({ result }, "result", 100);
          }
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

export default app;
