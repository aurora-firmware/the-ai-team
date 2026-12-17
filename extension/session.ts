import { existsSync } from "node:fs";
import {
  type ExtensionAPI,
  type ExtensionCommandContext,
  type ExtensionContext,
  type SessionEntry,
  SessionManager,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import { Value } from "typebox/value";
import { chooseModel, type RoleModel, RoleModelSchema, readTiers, TIERS, type Tier } from "./models.ts";
import { type Role, ROLES, readRole } from "./plugin.ts";

const BRIEF_TYPE = "ai-team-brief";
/** How pi 1.10.0 says that a conversation is too short to compact, or was compacted just before. */
const NOTHING_TO_COMPACT = /^(Nothing to compact|Already compacted)/;
const REPORT_REQUEST =
  "Your run ended without a report. Return it now with the tool `ai_team_session`, operation `return`.";
const COMMAND = "ai-team-session";
const OPERATIONS = ["fresh", "branch", "branch_compact", "resume", "return", "compact"] as const;

type WithSession = NonNullable<NonNullable<Parameters<ExtensionCommandContext["fork"]>[1]>["withSession"]>;
/** A conversation this extension has opened. Only its own context may be used from then on. */
type OpenedSession = Parameters<WithSession>[0];

/** The details of the message that starts a role. They make its conversation that role's. */
export interface Brief {
  role: Role;
  /** The file of the conversation that started the role. */
  parent: string;
  /** The model the role runs on. */
  model: RoleModel;
}

const BriefSchema = Type.Object({
  role: Type.Enum(ROLES),
  parent: Type.String(),
  model: RoleModelSchema,
});

/** What the agent asks for with the tool. */
export interface SessionRequest {
  operation: (typeof OPERATIONS)[number];
  role?: Role;
  tier?: (typeof TIERS)[number];
  /** The brief, the report, or what a compaction must keep. */
  text: string;
}

/** The conversation in which the agent asks. */
export interface Conversation {
  /** The role whose conversation it is; none in the main conversation. */
  role: Role | undefined;
  /** False when pi keeps the conversation in memory only. */
  isSaved: boolean;
  /** Whether the current run has already asked for an operation. */
  hasRequest: boolean;
  /** The roles this conversation has started; needed only for `resume`. */
  startedRoles?: readonly Role[];
  /** The file of the conversation that started the role, when it no longer exists. */
  missingParent?: string | undefined;
}

/** Why the request may not be carried out, or nothing when it may. */
export function refusal(request: SessionRequest, conversation: Conversation): string | undefined {
  if (conversation.hasRequest) {
    return "This run has already asked for an operation. End the run, so that it is carried out.";
  }
  if (request.operation === "compact") return undefined;
  if (!conversation.isSaved) {
    return `pi does not save this conversation, so \`${request.operation}\` is not possible in it.`;
  }
  if (request.operation === "return") {
    if (conversation.role === undefined) {
      return "Only a role returns a report, and this is the main conversation.";
    }
    // pi would open a new, empty conversation at the path and say nothing.
    return conversation.missingParent === undefined
      ? undefined
      : `The conversation that started this role is gone: ${conversation.missingParent} does not exist. ` +
          "Give the report here and tell the product owner.";
  }
  if (conversation.role !== undefined) {
    return `Only the main conversation starts a role. This one is the ${conversation.role}'s.`;
  }
  if (request.role === undefined) return `Name the role for \`${request.operation}\`.`;
  if (request.operation === "resume" && !conversation.startedRoles?.includes(request.role)) {
    return `This conversation has started no ${request.role}, so there is none to resume. Start one instead.`;
  }
  return undefined;
}

/** What a settled run leads to. */
export type SettledAction = "carry out" | "ask for report" | "warn" | "none";

/** The roles whose run must end with a report. */
const REPORTING_ROLES: readonly Role[] = ["planner", "developer", "reviewer", "architect"];

/** What follows a run that has settled, from how it ended and what it asked for. */
export function settledAction(run: {
  aborted: boolean;
  hasRequest: boolean;
  role: Role | undefined;
  /** How often this role has been asked for its report since the product owner last wrote. */
  reportsAsked: number;
  /** Whether the last answer of the run holds a question mark. */
  endedWithQuestion: boolean;
}): SettledAction {
  if (run.aborted) return "none";
  if (run.hasRequest) return "carry out";
  if (run.role === undefined || !REPORTING_ROLES.includes(run.role)) return "none";
  // A Planner may end with a question for the product owner, and then pi waits for the answer.
  if (run.role === "planner" && run.endedWithQuestion) return "none";
  return run.reportsAsked === 0 ? "ask for report" : "warn";
}

/** Whether the last answer of the open conversation holds a question mark. */
function endsWithQuestion(ctx: ExtensionContext): boolean {
  const last = ctx.sessionManager
    .getBranch()
    .findLast((entry) => entry.type === "message" && entry.message.role === "assistant");
  if (last?.type !== "message" || last.message.role !== "assistant") return false;
  return last.message.content.some((part) => part.type === "text" && part.text.includes("?"));
}

/** The brief of the open conversation, or nothing in the main conversation. */
export function currentBrief(ctx: ExtensionContext): Brief | undefined {
  return lastBrief(ctx.sessionManager.getBranch());
}

function lastBrief(entries: SessionEntry[]): Brief | undefined {
  const last = entries.findLast(
    (entry) => entry.type === "custom_message" && entry.customType === BRIEF_TYPE,
  );
  return last?.type === "custom_message" ? readBrief(last) : undefined;
}

/** The brief in a message, or nothing when the message is no brief. */
export function readBrief(message: { customType: string; details?: unknown }): Brief | undefined {
  const { customType, details } = message;
  return customType === BRIEF_TYPE && Value.Check(BriefSchema, details) ? details : undefined;
}

/** The newest conversation, by creation, of each role that the open conversation started. */
async function startedConversations(ctx: ExtensionContext): Promise<Map<Role, string>> {
  const { sessionManager } = ctx;
  const parent = sessionManager.getSessionFile();
  const sessions = await SessionManager.list(ctx.cwd, sessionManager.getSessionDir());
  const children = sessions
    .filter((session) => parent !== undefined && session.parentSessionPath === parent)
    .sort((a, b) => a.created.getTime() - b.created.getTime());
  const files = new Map<Role, string>();
  for (const { path } of children) {
    const brief = lastBrief(SessionManager.open(path).getBranch());
    if (brief !== undefined) files.set(brief.role, path);
  }
  return files;
}

/** The model and thinking level in use in the open conversation. */
function currentModel(ctx: ExtensionContext): RoleModel {
  const { model, thinkingLevel } = ctx;
  if (model === undefined || thinkingLevel === undefined) throw new Error("No model is selected in pi.");
  return { provider: model.provider, id: model.id, thinkingLevel };
}

/** The model the role runs on. The product owner is told when the model of its tier is gone. */
function decideModel(ctx: ExtensionContext, role: Role, tier: Tier | undefined): RoleModel {
  const { model, unavailable } = chooseModel({
    tier,
    definitionModel: readRole(role).model,
    tiers: readTiers(),
    available: ctx.modelRegistry.getAvailable(),
    main: currentModel(ctx),
  });
  if (unavailable !== undefined) {
    const { tier: lost, model: gone } = unavailable;
    ctx.ui.notify(
      `The model of ${lost}, ${gone.provider}/${gone.id}, is not available in pi: the ${role} runs on the main conversation's model.`,
      "warning",
    );
  }
  return model;
}

/** Puts the open conversation on the model: a new one starts on pi's defaults. */
export async function applyModel(pi: ExtensionAPI, ctx: ExtensionContext, wanted: RoleModel): Promise<void> {
  const model = ctx.modelRegistry.find(wanted.provider, wanted.id);
  if (model === undefined || !(await pi.setModel(model))) {
    throw new Error(`The role's model ${wanted.provider}/${wanted.id} is not available in pi.`);
  }
  pi.setThinkingLevel(wanted.thinkingLevel);
}

/** Starts the role's run in the open conversation. */
async function sendBrief(session: OpenedSession, brief: Brief, text: string): Promise<void> {
  const message = { customType: BRIEF_TYPE, content: text, display: true, details: brief };
  await session.sendMessage(message, { triggerTurn: true });
}

async function startFresh(ctx: ExtensionCommandContext, brief: Brief, text: string): Promise<void> {
  await ctx.newSession({
    parentSession: brief.parent,
    withSession: (session) => sendBrief(session, brief, text),
  });
}

/** Compacts the open conversation, and resolves with the reason when pi did not finish. */
async function compact(ctx: ExtensionContext, focus?: string): Promise<string | undefined> {
  return new Promise((resolve) => {
    ctx.compact({
      customInstructions: focus,
      onComplete: () => resolve(undefined),
      // With nothing to compact, the work goes on with the conversation as it is.
      onError: ({ message }) => resolve(NOTHING_TO_COMPACT.test(message) ? undefined : message),
    });
  });
}

function warnNotCompacted(ctx: ExtensionContext, reason: string, hasNotes = false): void {
  const back = hasNotes ? " What you wrote meanwhile is back in the editor." : "";
  ctx.ui.notify(`The compaction did not finish, so the ai-team started nothing: ${reason}${back}`, "warning");
}

/** Opens a copy of the conversation up to its last entry. */
async function openBranch(ctx: ExtensionCommandContext): Promise<OpenedSession> {
  const last = ctx.sessionManager.getLeafId();
  if (last === null) throw new Error("This conversation is empty, so there is nothing to branch from.");
  // The work in the copy starts after `fork` has ended, because pi empties its editor then.
  const { promise, resolve } = Promise.withResolvers<OpenedSession>();
  const { cancelled } = await ctx.fork(last, { position: "at", withSession: async (session) => resolve(session) });
  if (cancelled) throw new Error("pi did not open a copy of this conversation.");
  return promise;
}

/**
 * Puts what the product owner wrote during a compaction back in the editor, before the draft that
 * was there. When pi stops a run it puts the notes that were still queued in the editor itself
 * (in front of the draft), so the editor is set from the notes and the draft, never from that text.
 */
function giveBack(main: OpenedSession, notes: readonly string[], draft: string): void {
  if (notes.length === 0) return;
  main.ui.setEditorText([...notes, ...(draft.trim() === "" ? [] : [draft])].join("\n\n"));
}

async function startCompactedBranch(
  ctx: ExtensionCommandContext,
  brief: Brief,
  text: string,
): Promise<void> {
  const session = await openBranch(ctx);
  notes.length = 0;
  const failure = await compact(session);
  // pi hands the notes written during the compaction to the conversation one after another, and
  // does not say when it is done: let it finish before the notes are counted.
  await new Promise((done) => setImmediate(done));
  // pi starts a run with what the product owner wrote during the compaction. It has no role, so it
  // is stopped: what was written stays in the conversation, and the role reads it with its brief.
  const draft = session.ui.getEditorText();
  session.abort();
  await session.waitForIdle();
  if (failure !== undefined) {
    const written = [...notes];
    await session.switchSession(brief.parent, {
      withSession: async (main) => {
        warnNotCompacted(main, failure, written.length > 0);
        giveBack(main, written, draft);
      },
    });
    return;
  }
  await sendBrief(session, brief, text);
}

async function resumeRole(ctx: ExtensionCommandContext, role: Role, parent: string, text: string): Promise<void> {
  const file = (await startedConversations(ctx)).get(role);
  if (file === undefined) throw new Error(`The ${role}'s conversation is gone, so it cannot be resumed.`);
  await ctx.switchSession(file, {
    // pi has put the role's conversation back on the model it ran on.
    withSession: (session) => sendBrief(session, { role, parent, model: currentModel(session) }, text),
  });
}

async function returnReport(ctx: ExtensionCommandContext, brief: Brief, text: string): Promise<void> {
  await ctx.switchSession(brief.parent, {
    withSession: (session) => session.sendUserMessage(`Report of the ${brief.role}:\n\n${text}`),
  });
}

/**
 * What the product owner wrote since a compaction of a branch began. It is kept outside
 * `registerSession`, because pi starts the extension again in each conversation it opens.
 */
const notes: string[] = [];

export function registerSession(pi: ExtensionAPI): void {
  let remembered: SessionRequest | undefined;
  let reportsAsked = 0;
  // The count starts again when the product owner writes, or with a new brief.
  pi.on("input", (event) => {
    if (event.source !== "extension") {
      reportsAsked = 0;
      notes.push(event.text);
    }
    return { action: "continue" };
  });
  pi.on("message_start", ({ message }) => {
    if (message.role === "custom" && message.customType === BRIEF_TYPE) reportsAsked = 0;
  });

  pi.registerTool({
    name: "ai_team_session",
    label: "ai-team session",
    description:
      "Moves the ai-team's work to another conversation or compacts this one, which ends the current run. " +
      "`fresh` starts a role in a new conversation that knows only the brief. " +
      "`branch` starts a role that knows this whole conversation and the brief. " +
      "`branch_compact` does the same with a summary of the earlier part of this conversation. " +
      "`resume` continues the latest conversation of a role this conversation started, with a new brief. " +
      "`return` ends a role's work and gives its report to the conversation that started it. " +
      "`compact` puts a summary in place of the earlier part of this conversation, which then goes on.",
    parameters: Type.Object({
      operation: Type.Enum(OPERATIONS),
      role: Type.Optional(Type.Enum(ROLES, { description: "The role to start or resume." })),
      tier: Type.Optional(Type.Enum(TIERS, { description: "The model tier the role needs." })),
      text: Type.String({
        description: "The brief for the role, the role's report, or what the summary of `compact` must keep.",
      }),
    }),
    async execute(_id, request, _signal, _onUpdate, ctx) {
      const brief = currentBrief(ctx);
      // Read before the decision, so that nothing else runs between it and remembering the request.
      const startedRoles = request.operation === "resume" ? [...(await startedConversations(ctx)).keys()] : [];
      const reason = refusal(request, {
        role: brief?.role,
        isSaved: ctx.sessionManager.getSessionFile() !== undefined,
        hasRequest: remembered !== undefined,
        startedRoles,
        missingParent: brief === undefined || existsSync(brief.parent) ? undefined : brief.parent,
      });
      if (reason !== undefined) throw new Error(reason);
      remembered = request;
      const text = `Accepted: \`${request.operation}\` is carried out when this run ends.`;
      return { content: [{ type: "text", text }], details: undefined, terminate: true };
    },
  });

  // pi changes sessions only from a command.
  pi.on("agent_settled", ({ aborted }, ctx) => {
    const role = currentBrief(ctx)?.role;
    const action = settledAction({
      aborted,
      hasRequest: remembered !== undefined,
      role,
      reportsAsked,
      endedWithQuestion: endsWithQuestion(ctx),
    });
    if (aborted) remembered = undefined;
    if (action === "carry out") {
      pi.sendUserMessage(`/${COMMAND}`, { expandPromptTemplates: true });
    } else if (action === "ask for report") {
      reportsAsked++;
      pi.sendUserMessage(REPORT_REQUEST);
    } else if (action === "warn") {
      ctx.ui.notify(`The ${role} ended its run without returning a report.`, "warning");
    }
  });

  pi.registerCommand(COMMAND, {
    description: "Used by the ai-team itself: carries out what its agent asked for",
    handler: async (_args, ctx) => {
      const request = remembered;
      remembered = undefined;
      if (request === undefined) return;
      const { operation, role, text } = request;
      const parent = ctx.sessionManager.getSessionFile();
      const brief = currentBrief(ctx);
      if (operation === "compact") {
        const failure = await compact(ctx, text);
        // What the product owner wrote during the compaction may already have started a run.
        if (failure === undefined) pi.sendUserMessage("Go on with the work.", { deliverAs: "followUp" });
        else warnNotCompacted(ctx, failure);
      } else if (operation === "return" && brief !== undefined) {
        await returnReport(ctx, brief, text);
      } else if (role !== undefined && parent !== undefined) {
        const started = { role, parent, model: decideModel(ctx, role, request.tier) };
        if (operation === "fresh") await startFresh(ctx, started, text);
        if (operation === "branch") await sendBrief(await openBranch(ctx), started, text);
        if (operation === "branch_compact") await startCompactedBranch(ctx, started, text);
        if (operation === "resume") await resumeRole(ctx, role, parent, text);
      }
    },
  });
}
