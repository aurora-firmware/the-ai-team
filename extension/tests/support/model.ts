import { EventEmitter, once } from "node:events";
import { createServer, type ServerResponse } from "node:http";
import { json } from "node:stream/consumers";
import { after } from "node:test";

/** One answer of the stand-in model: text that ends the run, a tool call, or several calls at once. */
export type Answer =
  | { text: string }
  | { tool: string; arguments: Record<string, unknown> }
  | { tools: { tool: string; arguments: Record<string, unknown> }[] };

export interface ModelRequest {
  /** The name of the model pi asked for. */
  model: string;
  /** The system prompt, the conversation and the tool results, in order. */
  messages: { role: string; text: string }[];
}

/** A local HTTP server in place of a model provider. It serves any model name. */
export interface StandInModel {
  /** Base URL for pi's `models.json`. */
  readonly url: string;
  /** Every request received, oldest first. */
  readonly requests: readonly ModelRequest[];
  /** Adds the next answers, one per request. A request with none left gets the text "ok". */
  answer(...answers: Answer[]): void;
  /** Keeps the next answer open until the returned function is called. */
  hold(): () => void;
  /** Resolves with the first matching request, received or to come, from index `from` on. */
  waitForRequest(
    matches: (request: ModelRequest) => boolean,
    from?: number,
  ): Promise<ModelRequest>;
}

/** Starts a stand-in model, which is stopped when the running test ends. */
export async function startModel(): Promise<StandInModel> {
  const requests = new Recording<ModelRequest>();
  const answers: Answer[] = [];
  const holds: Promise<void>[] = [];

  const server = createServer(async (incoming, response) => {
    const request = readRequest(await json(incoming));
    const answer = answers.shift() ?? { text: "ok" };
    const held = holds.shift();
    response.writeHead(200, { "content-type": "text/event-stream" });
    response.flushHeaders();
    requests.add(request);
    await held;
    writeAnswer(response, request.model, answer);
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  after(async () => {
    server.close();
    server.closeAllConnections();
  });

  const address = server.address();
  if (address === null || typeof address === "string") {
    throw new Error(`The stand-in model has no port: ${address}`);
  }
  return {
    url: `http://127.0.0.1:${address.port}/v1`,
    requests: requests.items,
    answer: (...next) => void answers.push(...next),
    hold: () => {
      const { promise, resolve } = Promise.withResolvers<void>();
      holds.push(promise);
      return resolve;
    },
    waitForRequest: (matches, from) => requests.waitFor(matches, from),
  };
}

/** What was said in the conversation: every message but the system's. */
export function conversation(request: ModelRequest | undefined): ModelRequest["messages"] {
  if (request === undefined) throw new Error("The model did not receive this request.");
  return request.messages.filter((message) => message.role !== "system");
}

/** What a test has recorded so far, and the wait for what is still to come. */
export class Recording<T> {
  readonly items: T[] = [];
  readonly #changes = new EventEmitter();
  #end: Error | undefined;

  add(item: T): void {
    this.items.push(item);
    this.#changes.emit("change");
  }

  /** Nothing more will come: a wait that is not satisfied fails with the reason. */
  end(reason: Error): void {
    this.#end ??= reason;
    this.#changes.emit("change");
  }

  async waitFor(matches: (item: T) => boolean, from = 0): Promise<T> {
    for (let index = from; ; index++) {
      while (index >= this.items.length) {
        if (this.#end) throw this.#end;
        await once(this.#changes, "change");
      }
      if (matches(this.items[index])) return this.items[index];
    }
  }
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readRequest(body: unknown): ModelRequest {
  if (
    !isRecord(body) ||
    typeof body.model !== "string" ||
    !Array.isArray(body.messages)
  ) {
    throw new Error(`Not a chat completion request: ${JSON.stringify(body)}`);
  }
  return { model: body.model, messages: body.messages.map(readMessage) };
}

function readMessage(message: unknown): { role: string; text: string } {
  if (!isRecord(message) || typeof message.role !== "string") {
    throw new Error(`Not a chat message: ${JSON.stringify(message)}`);
  }
  const { role, content } = message;
  if (typeof content === "string") return { role, text: content };
  const parts: unknown[] = Array.isArray(content) ? content : [];
  const text = parts
    .map((part) => (isRecord(part) && typeof part.text === "string" ? part.text : ""))
    .join("");
  return { role, text };
}

/** Writes the answer as the two chunks of a streamed OpenAI chat completion. */
function writeAnswer(response: ServerResponse, model: string, answer: Answer): void {
  const id = crypto.randomUUID();
  const write = (delta: object, finishReason: string | null) => {
    const choices = [{ index: 0, delta, finish_reason: finishReason }];
    const chunk = { id, object: "chat.completion.chunk", created: 0, model, choices };
    response.write(`data: ${JSON.stringify(chunk)}\n\n`);
  };
  if ("text" in answer) {
    write({ role: "assistant", content: answer.text }, null);
    write({}, "stop");
  } else {
    const calls = "tools" in answer ? answer.tools : [answer];
    const toolCalls = calls.map((call, index) => ({
      index,
      id: `${id}-${index}`,
      type: "function",
      function: { name: call.tool, arguments: JSON.stringify(call.arguments) },
    }));
    write({ role: "assistant", tool_calls: toolCalls }, null);
    write({}, "tool_calls");
  }
  response.end("data: [DONE]\n\n");
}
