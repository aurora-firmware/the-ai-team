import { existsSync } from "node:fs";
import type {
  ExtensionAPI,
  ExtensionCommandContext,
  ExtensionContext,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import { Value } from "typebox/value";
import { type Role, ROLES } from "./plugin.ts";

const BRIEF_TYPE = "ai-team-brief";
/** How pi 1.10.0 says that a conversation is too short to compact, or was compacted just before. */
const NOTHING_TO_COMPACT = /^(Nothing to compact|Already compacted)/;
const COMMAND = "ai-team-session";
const OPERATIONS = ["fresh", "branch", "branch_compact", "resume", "return", "compact"] as const;
const TIERS = ["cheap", "standard", "top"] as const;

type WithSession = NonNullable<NonNullable<Parameters<ExtensionCommandContext["fork"]>[1]>["withSession"]>;
/** A conversation this extension has opened. Only its own context may be used from then on. */
type OpenedSession = Parameters<WithSession>[0];

type ThinkingLevel = ReturnType<ExtensionAPI["getThinkingLevel"]>;
const THINKING_LEVELS = [
  "off",
  "minimal",
  "low",
  "medium",
  "high",
  "xhigh",
  "max",
] as const satisfies readonly ThinkingLevel[];

export interface RoleModel {
  provider: string;
  id: string;
  thinkingLevel: ThinkingLevel;
}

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
  model: Type.Object({
    provider: Type.String(),
    id: Type.String(),
    thinkingLevel: Type.Enum(THINKING_LEVELS),
  }),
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

/** The brief of the open conversation, or nothing in the main conversation. */
export function currentBrief(ctx: ExtensionContext): Brief | undefined {
  const last = ctx.sessionManager
    .getBranch()
    .findLast((entry) => entry.type === "custom_message" && entry.customType === BRIEF_TYPE);
  return last?.type === "custom_message" ? readBrief(last) : undefined;
}

/** The brief in a message, or nothing when the message is no brief. */
export function readBrief(message: { customType: string; details?: unknown }): Brief | undefined {
  const { customType, details } = message;
  return customType === BRIEF_TYPE && Value.Check(BriefSchema, details) ? details : undefined;
}

/** The model and thinking level in use in the open conversation. */
function currentModel(pi: ExtensionAPI, ctx: ExtensionContext): RoleModel {
  if (ctx.model === undefined) throw new Error("No model is selected in pi.");
  return { provider: ctx.model.provider, id: ctx.model.id, thinkingLevel: pi.getThinkingLevel() };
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

function warnNotCompacted(ctx: ExtensionContext, reason: string): void {
  ctx.ui.notify(`The compaction did not finish, so the ai-team started nothing: ${reason}`, "warning");
}

/** Opens a copy of the conversation up to its last entry. */
async function branch(ctx: ExtensionCommandContext, withSession: WithSession): Promise<void> {
  const last = ctx.sessionManager.getLeafId();
  if (last === null) throw new Error("This conversation is empty, so there is nothing to branch from.");
  await ctx.fork(last, { position: "at", withSession });
}

async function startCompactedBranch(ctx: ExtensionCommandContext, brief: Brief, text: string): Promise<void> {
  await branch(ctx, async (session) => {
    const failure = await compact(session);
    if (failure === undefined) return sendBrief(session, brief, text);
    await session.switchSession(brief.parent, {
      withSession: async (main) => warnNotCompacted(main, failure),
    });
  });
}

async function returnReport(ctx: ExtensionCommandContext, brief: Brief, text: string): Promise<void> {
  await ctx.switchSession(brief.parent, {
    withSession: (session) => session.sendUserMessage(`Report of the ${brief.role}:\n\n${text}`),
  });
}

export function registerSession(pi: ExtensionAPI): void {
  let remembered: SessionRequest | undefined;

  pi.registerTool({
    name: "ai_team_session",
    label: "ai-team session",
    description:
      "Moves the ai-team's work to another conversation, which ends the current run. " +
      "`fresh` starts a role in a new conversation that knows only the brief. " +
      "`return` ends a role's work and gives its report to the conversation that started it.",
    parameters: Type.Object({
      operation: Type.Enum(OPERATIONS),
      role: Type.Optional(Type.Enum(ROLES, { description: "The role to start." })),
      tier: Type.Optional(Type.Enum(TIERS, { description: "The model tier the role needs." })),
      text: Type.String({ description: "The brief for the role, or the role's report." }),
    }),
    async execute(_id, request, _signal, _onUpdate, ctx) {
      const brief = currentBrief(ctx);
      const reason = refusal(request, {
        role: brief?.role,
        isSaved: ctx.sessionManager.getSessionFile() !== undefined,
        hasRequest: remembered !== undefined,
        missingParent: brief === undefined || existsSync(brief.parent) ? undefined : brief.parent,
      });
      if (reason !== undefined) throw new Error(reason);
      remembered = request;
      const text = `Accepted: \`${request.operation}\` is carried out when this run ends.`;
      return { content: [{ type: "text", text }], details: undefined, terminate: true };
    },
  });

  // pi changes sessions only from a command.
  pi.on("agent_settled", () => {
    if (remembered !== undefined) pi.sendUserMessage(`/${COMMAND}`, { expandPromptTemplates: true });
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
      if (operation === "return" && brief !== undefined) {
        await returnReport(ctx, brief, text);
      } else if (role !== undefined && parent !== undefined) {
        const started = { role, parent, model: currentModel(pi, ctx) };
        if (operation === "fresh") await startFresh(ctx, started, text);
        if (operation === "branch") await branch(ctx, (session) => sendBrief(session, started, text));
        if (operation === "branch_compact") await startCompactedBranch(ctx, started, text);
      }
    },
  });
}
