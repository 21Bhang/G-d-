/**
 * Route definitions — maps URL paths to language learning modules.
 *
 * Each route pairs a path with a hook that manages that page's state and SSE streaming.
 */
import { defineRoutes } from "@w3cj/ruta";
import { App } from "./components/app/index.js";
import { useDictionaryChat } from "./hooks/use-dictionary-chat.js";
import { useConversationChat } from "./hooks/use-conversation-chat.js";

export const routes = defineRoutes(route => [
  route("/", () => <App chat={useConversationChat()} />),
  route("/dictionary", () => <App chat={useDictionaryChat()} />),
  // route("/grammar", () => <App chat={useGrammarChat()} />),
  // route("/phrase-builder", () => <App chat={usePhraseBuilderChat()} />),
  // route("/stories", () => <App chat={useStoryReaderChat()} />),
]);

declare module "@w3cj/ruta" {
  // eslint-disable-next-line ts/consistent-type-definitions
  interface Register {
    routes: typeof routes;
  }
}
