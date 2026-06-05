# Rizwan's Claude Skills

A personal collection of [Claude Code](https://claude.com/claude-code) agent
skills. Each skill lives in its own folder with a `SKILL.md` (the skill
definition Claude reads) plus any helper scripts it ships.

## Install

Clone anywhere, then link (or copy) the skills you want into
`~/.claude/skills/`:

```powershell
# Windows (junction — no admin needed)
git clone https://github.com/Risu-swift/Rizwans-ClaudeSkills.git
New-Item -ItemType Junction -Path "$env:USERPROFILE\.claude\skills\place-asset" -Target ".\Rizwans-ClaudeSkills\place-asset"
```

```bash
# macOS / Linux
git clone https://github.com/Risu-swift/Rizwans-ClaudeSkills.git
ln -s "$(pwd)/Rizwans-ClaudeSkills/place-asset" ~/.claude/skills/place-asset
```

Linking (rather than copying) means `git pull` updates the skill in place.

## Skills

| Skill                          | What it does                                                          |
| ------------------------------ | --------------------------------------------------------------------- |
| [place-asset](./place-asset/)  | Pixel-perfect placement of design exports (PNG/SVG) by template-matching against master design renders; derives fonts/sizes/letter-spacing for live text; ships a framework-agnostic reference-overlay + measure dev tool. Python helpers need `opencv-python`, `numpy`, `pillow`. |

## Layout

```
<skill-name>/
  SKILL.md        # skill definition (frontmatter: name + description)
  *.py / *.js     # helper scripts the skill invokes
```
