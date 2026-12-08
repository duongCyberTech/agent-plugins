/**
 * Task Resolver plugin for OpenCode.
 *
 * It does one thing: it makes this plugin's skills/ folder visible to OpenCode's
 * native `skill` tool, so nothing has to be copied or symlinked.
 *
 * OpenCode 1.x reads the named export and calls its `config` hook.
 * OpenCode 2.x reads the default export and calls `setup(ctx)`.
 * No dependencies.
 */

import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const skillsDir = path.resolve(here, '../../skills');

// Reads `key: value` lines only, which is all SKILL.md's name and description need.
const readSkill = (file) => {
  const text = fs.readFileSync(file, 'utf8');
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!match) return { frontmatter: {}, content: text };
  const frontmatter = {};
  for (const line of match[1].split(/\r?\n/)) {
    const colon = line.indexOf(':');
    if (colon <= 0 || /^\s/.test(line)) continue;
    frontmatter[line.slice(0, colon).trim()] = line.slice(colon + 1).trim().replace(/^(["'])([\s\S]*)\1$/, '$2');
  }
  return { frontmatter, content: match[2] };
};

const listSkills = () => {
  if (!fs.existsSync(skillsDir)) return [];
  const skills = [];
  for (const entry of fs.readdirSync(skillsDir, { withFileTypes: true })) {
    const file = path.join(skillsDir, entry.name, 'SKILL.md');
    if (!entry.isDirectory() || entry.name.startsWith('.') || !fs.existsSync(file)) continue;
    const { frontmatter, content } = readSkill(file);
    skills.push({
      id: entry.name,
      name: frontmatter.name || entry.name,
      ...(frontmatter.description ? { description: frontmatter.description } : {}),
      path: file,
      content,
    });
  }
  return skills;
};

// OpenCode 1.x: add the folder to `skills.paths`.
export const TaskResolverPlugin = async () => ({
  config: async (config) => {
    if (Array.isArray(config.skills)) return; // 2.x shape: setup() registers the skills
    config.skills = config.skills || {};
    config.skills.paths = config.skills.paths || [];
    if (!config.skills.paths.includes(skillsDir)) config.skills.paths.push(skillsDir);
  },
});

// OpenCode 2.x: register each skill. Errors are logged, never thrown, because a
// plugin that throws here is disabled by the host.
async function setup(ctx) {
  if (!ctx || !ctx.skill || typeof ctx.skill.transform !== 'function') return;
  try {
    const skills = listSkills();
    await ctx.skill.transform((draft) => {
      for (const skill of skills) {
        try {
          draft.add(skill);
        } catch (err) {
          console.error(`[task-resolver] skill "${skill.id}" was rejected by OpenCode:`, err);
        }
      }
    });
  } catch (err) {
    console.error('[task-resolver] skill registration failed:', err);
  }
}

export default { id: 'task-resolver', server: TaskResolverPlugin, setup };
