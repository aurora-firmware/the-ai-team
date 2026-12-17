import { existsSync, readFileSync } from "node:fs";
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { type ExtensionAPI, type ExtensionCommandContext, getAgentDir } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import { Value } from "typebox/value";

export const TIERS = ["cheap", "standard", "top"] as const;
export type Tier = (typeof TIERS)[number];

export type ThinkingLevel = ReturnType<ExtensionAPI["getThinkingLevel"]>;
export const THINKING_LEVELS = [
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

/** The model chosen for each tier; a tier that is not set has none. */
export type Tiers = Partial<Record<Tier, RoleModel>>;

export const RoleModelSchema = Type.Object({
  provider: Type.String(),
  id: Type.String(),
  thinkingLevel: Type.Enum(THINKING_LEVELS),
});

const TiersSchema = Type.Partial(Type.Object({
  cheap: RoleModelSchema,
  standard: RoleModelSchema,
  top: RoleModelSchema,
}));

const FILE_NAME = "ai-team.json";
const NOT_SET = "Not set: use the main conversation's model";
/** The tier of each value of the `model` field of a role's definition. */
const TIER_OF_DEFINITION_MODEL: Record<string, Tier> = { haiku: "cheap", sonnet: "standard", opus: "top" };

export interface ModelChoice {
  model: RoleModel;
  /** The tier whose model pi no longer offers, and which model that was. */
  unavailable?: { tier: Tier; model: RoleModel };
}

/**
 * The model a role runs on: the model of its tier when pi offers it, otherwise the main
 * conversation's. Without a tier, the `model` field of the role's definition names it.
 */
export function chooseModel(wanted: {
  tier?: Tier | undefined;
  definitionModel: string;
  tiers: Tiers;
  available: readonly { provider: string; id: string }[];
  main: RoleModel;
}): ModelChoice {
  const { available, main } = wanted;
  const tier = wanted.tier ?? TIER_OF_DEFINITION_MODEL[wanted.definitionModel];
  const chosen = tier === undefined ? undefined : wanted.tiers[tier];
  if (tier === undefined || chosen === undefined) return { model: main };
  const isAvailable = available.some(({ provider, id }) => provider === chosen.provider && id === chosen.id);
  return isAvailable ? { model: chosen } : { model: main, unavailable: { tier, model: chosen } };
}

/** The file of the tiers, in pi's personal folder and so the same in every project. */
export function tiersFile(): string {
  return join(getAgentDir(), FILE_NAME);
}

/** The tiers in the file, which is checked before use; none when there is no file. */
export function readTiers(file: string = tiersFile()): Tiers {
  if (!existsSync(file)) return {};
  let content: unknown;
  try {
    content = JSON.parse(readFileSync(file, "utf8"));
  } catch (error) {
    throw new Error(`${file} is not valid JSON, so no model tier is read: ${String(error)}. Fix or delete it.`);
  }
  if (!Value.Check(TiersSchema, content)) {
    const [first] = Value.Errors(TiersSchema, content);
    throw new Error(
      `${file} does not hold model tiers (${first?.instancePath || "/"} ${first?.message ?? "is wrong"}). Fix or delete it.`,
    );
  }
  return content;
}

async function writeTiers(tiers: Tiers): Promise<void> {
  const file = tiersFile();
  await mkdir(getAgentDir(), { recursive: true });
  await writeFile(file, `${JSON.stringify(tiers, null, 2)}\n`);
}

const label = ({ provider, id }: { provider: string; id: string }) => `${provider}/${id}`;

function describeTier(tier: Tier, model: RoleModel | undefined): string {
  return model === undefined ? `${tier}: not set` : `${tier}: ${label(model)}, thinking ${model.thinkingLevel}`;
}

/** Sets or clears one tier with pi's selection dialogs. */
async function chooseTier(ctx: ExtensionCommandContext): Promise<void> {
  const tiers = readTiers();
  const lines = TIERS.map((tier) => describeTier(tier, tiers[tier]));
  const picked = await ctx.ui.select("Model tiers: choose one to set or clear", lines);
  const tier = TIERS[lines.findIndex((line) => line === picked)];
  if (tier === undefined) return;

  const available = ctx.modelRegistry.getAvailable();
  const names = available.map(label);
  const name = await ctx.ui.select(`Model for ${tier}`, [NOT_SET, ...names]);
  if (name === undefined) return;
  const { [tier]: _cleared, ...others } = tiers;
  if (name === NOT_SET) {
    await writeTiers(others);
    ctx.ui.notify(`${tier} is not set.`, "info");
    return;
  }
  const model = available[names.indexOf(name)];
  if (model === undefined) return;
  const level = await ctx.ui.select(`Thinking level for ${name}`, [...THINKING_LEVELS]);
  const thinkingLevel = THINKING_LEVELS.find((candidate) => candidate === level);
  if (thinkingLevel === undefined) return;
  await writeTiers({ ...others, [tier]: { provider: model.provider, id: model.id, thinkingLevel } });
  ctx.ui.notify(`${tier} runs on ${name}, thinking ${thinkingLevel}.`, "info");
}

export function registerModels(pi: ExtensionAPI): void {
  pi.registerCommand("ai-models", {
    description: "Choose the model and thinking level of the ai-team's tiers, for all projects",
    handler: async (_args, ctx) => chooseTier(ctx),
  });
}
