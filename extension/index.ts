import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { registerBoard, showRole } from "./board.ts";
import { registerCli } from "./cli.ts";
import { registerFiles } from "./files.ts";
import { registerModels } from "./models.ts";
import { type Role, readRole, readSkills, skillMessage, skillsSection } from "./plugin.ts";
import { applyModel, currentBrief, readBrief, registerSession } from "./session.ts";

const STATUS = "ai-team";

export default function (pi: ExtensionAPI): void {
  registerCli(pi);
  registerSession(pi);
  registerModels(pi);
  registerFiles(pi);
  registerBoard(pi);

  /** The status entry and the board name the same role. */
  const setRole = (ctx: ExtensionContext, role: Role | undefined) => {
    ctx.ui.setStatus(STATUS, role ?? "main");
    showRole(role);
  };

  pi.on("session_start", (_event, ctx) => {
    setRole(ctx, currentBrief(ctx)?.role);
  });

  // The files are read again before each run, so an edited role or skill is used with no reload.
  pi.on("before_agent_start", async (event, ctx) => {
    // The brief that starts this run is not in the conversation yet.
    const starting = event.messageType === "custom" ? readBrief(event.message) : undefined;
    const role = (starting ?? currentBrief(ctx))?.role;
    setRole(ctx, role);
    event.systemPromptOptions.sections = {
      ...event.systemPromptOptions.sections,
      "ai-team-skills": skillsSection(readSkills()),
      ...(role && { "ai-team-role": readRole(role).instructions }),
    };
    if (starting !== undefined) await applyModel(pi, ctx, starting.model);
  });

  for (const skill of readSkills().filter((candidate) => candidate.userInvocable)) {
    pi.registerCommand(`ai-team:${skill.name}`, {
      description: skill.description,
      handler: async (args) => {
        const current = readSkills().find((candidate) => candidate.name === skill.name);
        pi.sendUserMessage(skillMessage(current ?? skill, args));
      },
    });
  }
}
