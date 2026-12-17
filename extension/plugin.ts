import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";

/** The absolute path of `plugin/`. */
export const PLUGIN_DIR = join(import.meta.dirname, "../plugin");
const SKILLS_DIR = join(PLUGIN_DIR, "skills");
const AGENTS_DIR = join(PLUGIN_DIR, "agents");
/** The skills that only work in Claude Code. */
const NOT_OFFERED = ["board", "changes"];
const ARGUMENTS_PLACE = "$ARGUMENTS";
const SKILL_PREFIX = "ai-team:";

export const ROLES = ["planner", "architect", "developer", "reviewer"] as const;
export type Role = (typeof ROLES)[number];

export interface RoleDefinition {
  /** The body of the definition and the text of each skill it preloads. */
  instructions: string;
  /** The `model` field of the definition. */
  model: string;
}

export interface Skill {
  name: string;
  description: string;
  /** The absolute path of the skill's `SKILL.md`. */
  file: string;
  /** False for a skill that only the agent uses. */
  userInvocable: boolean;
}

/** Lists the skills of `plugin/skills/`, read from the files now. */
export function readSkills(): Skill[] {
  return readdirSync(SKILLS_DIR, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && !NOT_OFFERED.includes(entry.name))
    .map((entry) => {
      const file = join(SKILLS_DIR, entry.name, "SKILL.md");
      const { frontmatter } = splitFrontmatter(readFileSync(file, "utf8"));
      return {
        name: entry.name,
        description: frontmatter.get("description") ?? "",
        file,
        userInvocable: frontmatter.get("user-invocable") !== "false",
      };
    })
    .sort((a, b) => a.name.localeCompare(b.name));
}

/** The skill's text without its frontmatter, read from the file now. */
export function skillText(skill: Skill): string {
  return splitFrontmatter(readFileSync(skill.file, "utf8")).body;
}

/**
 * Puts the arguments in place of `$ARGUMENTS`, or after the text when it has no such place.
 * The arguments are used as typed: no character of theirs has a meaning in the text.
 */
export function fillArguments(text: string, args: string): string {
  if (text.includes(ARGUMENTS_PLACE)) return text.split(ARGUMENTS_PLACE).join(args);
  return args === "" ? text : `${text}\n\n${args}`;
}

/** The message a skill command sends: the skill's text, its arguments and the folder it is in. */
export function skillMessage(skill: Skill, args: string): string {
  const folder = `The folder of this skill, \`\${CLAUDE_SKILL_DIR}\`, is ${dirname(skill.file)}.`;
  return `${folder}\n\n${fillArguments(skillText(skill), args).trim()}`;
}

/** The content of the system-prompt section `ai-team-skills`. */
export function skillsSection(skills: Skill[]): string {
  const rule =
    "A skill name in the ai-team's text, with or without `ai-team:`, means the skill listed here. " +
    "Read its file before you follow it.";
  const lines = skills.map(
    (skill) => `- ai-team:${skill.name}: ${skill.description} (file: ${skill.file})`,
  );
  return [rule, ...lines].join("\n");
}

/** The role's definition in `plugin/agents/`, with its skills, read from the files now. */
export function readRole(role: Role): RoleDefinition {
  const file = join(AGENTS_DIR, `${role}.md`);
  const { frontmatter, body } = splitFrontmatter(readFileSync(file, "utf8"));
  const skills = readSkills();
  const preloaded = (frontmatter.get("skills") ?? "").split(/\s+/).filter((name) => name !== "");
  const texts = preloaded.map((name) => {
    const skill = skills.find((candidate) => `${SKILL_PREFIX}${candidate.name}` === name);
    if (skill === undefined) throw new Error(`${file} preloads "${name}", which is no skill of the plugin.`);
    return skillMessage(skill, "");
  });
  return {
    instructions: [body.trim(), ...texts].join("\n\n"),
    model: frontmatter.get("model") ?? "",
  };
}

function splitFrontmatter(text: string): { frontmatter: Map<string, string>; body: string } {
  const match = /^---\r?\n([^]*?)\r?\n---\r?\n?([^]*)$/.exec(text);
  if (match === null) return { frontmatter: new Map(), body: text };
  const frontmatter = new Map<string, string>();
  for (const line of (match[1] ?? "").split(/\r?\n/)) {
    const separator = line.indexOf(":");
    if (separator > 0) frontmatter.set(line.slice(0, separator), line.slice(separator + 1).trim());
  }
  return { frontmatter, body: match[2] ?? "" };
}
