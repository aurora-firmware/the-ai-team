import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { registerCli } from "./cli.ts";
import { readSkills, skillMessage, skillsSection } from "./plugin.ts";

export default function (pi: ExtensionAPI): void {
  registerCli(pi);

  pi.on("session_start", (_event, ctx) => {
    ctx.ui.setStatus("ai-team", "main");
  });

  // The files are read again before each run, so an edited skill is used with no reload.
  pi.on("before_agent_start", (event) => {
    event.systemPromptOptions.sections = {
      ...event.systemPromptOptions.sections,
      "ai-team-skills": skillsSection(readSkills()),
    };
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
