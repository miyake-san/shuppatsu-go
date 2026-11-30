#!/usr/bin/env python3
"""Build every distribution of the shuppatsu-go kit from its sources.

Sources of truth
  skills/          Agent Skills (SKILL.md folders). Read as-is by `npx skills add`,
                   the Claude Code plugin, Antigravity, Kiro, Codex, Cursor...
  .kiro/agents     Specialist agents (Kiro format)
  .kiro/steering   Rules (Kiro format)
  .kiro/hooks, .kiro/settings, .kiro/providers, .kiro/shp-kit.md   Kiro-only files

Generated (committed, never edit by hand)
  .kiro/skills/    copy of skills/ so the repo works as a Kiro template
  agents/          Claude Code subagents, from .kiro/agents (Claude plugin root)

Generated (dist/, committed so restricted environments can download them)
  shuppatsu-go-kiro-kit-project.zip, shuppatsu-go-kiro-kit-global.zip
  shuppatsu-go-kit-claude-antigravity.zip

Usage (repo root):
  python scripts/build.py          write everything
  python scripts/build.py --check  exit 1 if generated files are stale (for CI)
"""
import io
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
KIRO = ROOT / ".kiro"
DIST = ROOT / "dist"
VERSION = "1.4.0"
TOP = "shuppatsu-go-kit-claude-antigravity"
FIXED_DATE = (2026, 1, 1, 0, 0, 0)  # reproducible zips

FM_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?(.*)\Z", re.S)


# ------------------------------------------------------------------ helpers
def split_fm(text):
    m = FM_RE.match(text)
    return (m.group(1), m.group(2)) if m else ("", text)


def fm_get(fm, key):
    m = re.search(rf"^{key}:\s*(.+)$", fm, re.M)
    return m.group(1).strip() if m else None


def fm_list(value):
    if value is None:
        return []
    value = value.strip()
    return json.loads(value) if value.startswith("[") else [value.strip("\"'")]


def adapt_body(text):
    """Make Kiro-specific wording portable (agents and rules; skills are already neutral)."""
    text = text.replace(".kiro/skills/shp-teach/references/go-sources.md", "../shp-teach/references/go-sources.md")
    text = text.replace("`.kiro/steering/*.md`", "the project rules files")
    text = text.replace(".kiro/steering/*.md", "the project rules files (steering)")
    text = text.replace(
        "in `.kiro/specs/`",
        "in your specs folder or ticket (for example `.kiro/specs/`, `docs/`, an issue)",
    )
    text = text.replace("`.kiro/specs/`", "your specs folder or ticket (for example `.kiro/specs/`, `docs/`, an issue)")
    return text


def read_tree(base, pattern="*"):
    """{posix relative path: bytes} for every file under base."""
    out = {}
    for f in sorted(base.rglob(pattern)):
        if f.is_file():
            out[f.relative_to(base).as_posix()] = f.read_bytes().replace(b"\r\n", b"\n")
    return out


class Zip:
    def __init__(self, path):
        DIST.mkdir(exist_ok=True)
        self.path = path
        self.z = zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)

    def add(self, name, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        info = zipfile.ZipInfo(name, FIXED_DATE)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        self.z.writestr(info, data)

    def close(self):
        self.z.close()
        print(f"  {self.path.relative_to(ROOT).as_posix()}  {self.path.stat().st_size // 1024} KiB")


# ------------------------------------------------------------------ agents
def parse_permissions(fm):
    rules = []
    for block in re.split(r"\n\s*- capability:", "\n" + fm)[1:]:
        cap = block.split("\n", 1)[0].strip()
        eff = re.search(r"effect:\s*(\w+)", block)
        mt = re.search(r"match:\s*(\[.*?\])", block, re.S)
        if eff and mt:
            rules.append((cap, eff.group(1), json.loads(mt.group(1))))
    return rules


def guardrails(fm):
    lines = []
    for cap, eff, matches in parse_permissions(fm):
        joined = ", ".join(f"`{m.strip()}`" for m in matches)
        if cap == "fs_write" and eff == "deny" and matches == ["**"]:
            lines.append("- You are READ-ONLY: never create, edit or delete files.")
        elif cap == "fs_read" and eff == "deny":
            lines.append(f"- Never read credential files: {joined}.")
        elif cap == "fs_write" and eff == "deny":
            lines.append(f"- Never write to: {joined}.")
        elif cap == "shell" and eff == "allow":
            lines.append(f"- Shell commands you may run freely: {joined}.")
        elif cap == "shell" and eff == "ask":
            lines.append(f"- Ask the user before running: {joined}.")
        elif cap == "shell" and eff == "deny":
            lines.append(f"- Never run: {joined}.")
    return ("\n\n## Guardrails\n\n" + "\n".join(lines) + "\n") if lines else ""


def claude_tools(tools):
    out = []
    if "read" in tools:
        out += ["Read", "Grep", "Glob"]
    if "write" in tools:
        out += ["Edit", "Write"]
    if "shell" in tools:
        out.append("Bash")
    if "web" in tools:
        out += ["WebFetch", "WebSearch"]
    return ", ".join(out)


def convert_agents():
    """[(name, claude_md, antigravity_workflow_md)] from .kiro/agents."""
    out = []
    for f in sorted((KIRO / "agents").glob("*.md")):
        fm, body = split_fm(f.read_text(encoding="utf-8").replace("\r\n", "\n"))
        name, desc = fm_get(fm, "name"), fm_get(fm, "description")
        body = adapt_body(body).strip() + guardrails(fm)
        claude = f"---\nname: {name}\ndescription: {desc}\ntools: {claude_tools(fm_list(fm_get(fm, 'tools')))}\n---\n\n{body}\n"
        workflow = (
            f"---\ndescription: {desc}\n---\n\n# {name}\n\n"
            f"Act as this specialist for the current task. Skills named below live in the workspace skills folder.\n\n{body}\n"
        )
        out.append((name, claude, workflow))
    return out


# ------------------------------------------------------------------ rules
RENAMES = {"product.md": "shp-product.md", "tech.md": "shp-tech.md", "structure.md": "shp-structure.md"}


def convert_rules():
    """[(filename, claude_text, antigravity_text)] from .kiro/steering."""
    out = []
    for f in sorted((KIRO / "steering").glob("*.md")):
        fm, body = split_fm(f.read_text(encoding="utf-8").replace("\r\n", "\n"))
        body = adapt_body(body)
        if fm_get(fm, "inclusion") == "fileMatch":
            pats = fm_list(fm_get(fm, "fileMatchPattern"))
            cfm = "---\npaths:\n" + "".join(f'  - "{p}"\n' for p in pats) + "---\n\n"
            afm = f'---\ntrigger: glob\nglobs: "{",".join(pats)}"\n---\n\n'
        else:
            cfm, afm = "", "---\ntrigger: always_on\n---\n\n"
        out.append((RENAMES.get(f.name, f.name), cfm + body, afm + body))
    return out


# ------------------------------------------------------------------ generated, committed files
def generated_files():
    """{repo-relative path: bytes} for files that live in git but are produced here."""
    files = {}
    for rel, data in read_tree(SKILLS).items():
        files[f".kiro/skills/{rel}"] = data
    for name, claude_md, _ in convert_agents():
        files[f"agents/{name}.md"] = claude_md.encode("utf-8")
    return files


def existing_generated():
    found = {}
    for base in (KIRO / "skills", ROOT / "agents"):
        if base.exists():
            for rel, data in read_tree(base).items():
                found[f"{base.relative_to(ROOT).as_posix()}/{rel}"] = data
    return found


def write_generated(files):
    for base in (KIRO / "skills", ROOT / "agents"):
        if base.exists():
            shutil.rmtree(base)
    for rel, data in files.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    print(f"  synced {len(files)} generated files (.kiro/skills, agents/)")


# ------------------------------------------------------------------ Kiro zips
def build_kiro_zips():
    skills = read_tree(SKILLS)
    # project zip: root maps onto .kiro/
    z = Zip(DIST / "shuppatsu-go-kiro-kit-project.zip")
    for rel, data in read_tree(KIRO).items():
        if rel.startswith("skills/"):
            continue  # take skills from the source folder below
        z.add(rel, data)
    for rel, data in skills.items():
        z.add(f"skills/{rel}", data)
    z.close()
    # global zip: only shp-* assets, no hooks/mcp/product steering
    z = Zip(DIST / "shuppatsu-go-kiro-kit-global.zip")
    z.add("shp-kit.md", (KIRO / "shp-kit.md").read_bytes())
    for rel, data in skills.items():
        z.add(f"skills/{rel}", data)
    for rel, data in read_tree(KIRO / "agents").items():
        z.add(f"agents/{rel}", data)
    for rel, data in read_tree(KIRO / "steering").items():
        if rel.startswith("shp-"):
            z.add(f"steering/{rel}", data)
    z.close()


# ------------------------------------------------------------------ Claude + Antigravity zip
CLAUDE_SETTINGS = {
    "_comment": "Example only. Merge into .claude/settings.json (project) or ~/.claude/settings.json (user). Do not overwrite an existing file.",
    "permissions": {
        "allow": [
            "Bash(go build:*)", "Bash(go test:*)", "Bash(go vet:*)", "Bash(go doc:*)",
            "Bash(go list:*)", "Bash(go version)", "Bash(go env:*)", "Bash(gofmt:*)",
            "Bash(git status)", "Bash(git diff:*)", "Bash(git log:*)",
        ],
        "deny": [
            "Read(./.env)", "Read(./.env.*)", "Read(**/*.pem)", "Read(**/*.key)",
            "Read(**/*.p12)", "Read(**/*.pfx)", "Read(**/secrets.*)", "Read(**/credentials*)",
            "Bash(git push --force:*)", "Bash(git push -f:*)", "Bash(git reset --hard:*)",
            "Bash(rm -rf:*)",
        ],
    },
}

INSTALL = """# shuppatsu-go kit for Claude and Antigravity (v{version})

Offline bundle of the kit. If you have Node 22.20+ and GitHub access, the one-liner is simpler:

```powershell
npx skills add miyake-san/shuppatsu-go --all
```

This bundle is for restricted environments and for the parts `npx skills` does not install (rules, subagents).
Everything is `shp-` prefixed, so it will not overwrite your own files.

## Contents

```text
AGENTS.md               always-on rules for any agent (copy to your project root)
claude-code/            Claude Code (CLI, desktop app, IDE extensions)
  .claude/skills/       24 shp-* skills
  .claude/agents/       shp-go-expert, shp-go-mentor, shp-go-reviewer, shp-aws-builder
  .claude/rules/        security (always), go-style (*.go), go-testing (*_test.go), product/tech/structure templates
  settings.example.json permissions: allow go tooling, deny credential files / destructive git
antigravity/            Google Antigravity
  .agents/skills/       same skills
  .agents/rules/        same rules (always_on / glob triggers)
  .agents/workflows/    the 4 specialists as slash commands (/shp-go-expert, ...)
claude-ai-skills/       one zip per skill, for claude.ai (web / desktop chat)
```

## Claude Code

Project level, from your project root (extract the bundle to a temp folder first):

```powershell
Expand-Archive .\\{top}.zip -DestinationPath $env:TEMP\\shp-kit -Force
Copy-Item -Recurse -Force $env:TEMP\\shp-kit\\{top}\\claude-code\\.claude .\\.claude
Copy-Item $env:TEMP\\shp-kit\\{top}\\AGENTS.md .\\AGENTS.md
```

User level: copy the contents of `claude-code\\.claude\\` into `%USERPROFILE%\\.claude\\`.
Claude Code reads `AGENTS.md` only when no `CLAUDE.md` exists; otherwise make a `CLAUDE.md` containing `@AGENTS.md`.
Check with `/skills`, `/agents`, `/memory`. Fill in `.claude/rules/shp-product.md`, `shp-tech.md`, `shp-structure.md`.
`settings.example.json` is optional: merge it into your `.claude/settings.json` by hand.

Plugin alternative (skills + subagents, no rules): `claude plugin marketplace add miyake-san/shuppatsu-go`, then
`claude plugin install shuppatsu-go@shuppatsu-go`.

## Antigravity

Workspace level, from your project root:

```powershell
Copy-Item -Recurse -Force $env:TEMP\\shp-kit\\{top}\\antigravity\\.agents .\\.agents
```

Global skills go in `%USERPROFILE%\\.gemini\\config\\skills\\` (the legacy `%USERPROFILE%\\.gemini\\antigravity\\skills\\` is still read by the IDE).
Per the Antigravity docs, skills live in `.agents/skills`; the rules and workflows folders follow the same
`.agents/` convention but their exact format is documented separately (https://antigravity.google/docs/rules): verify after copying.

## Claude.ai (web or desktop chat)

Settings > Capabilities > Skills > Upload skill, using the zips in `claude-ai-skills/` (skill folder at each zip's root).
Start with `shp-router`, `shp-teach`, `shp-go-review`, `shp-tdd`. Rules and subagents do not exist in claude.ai;
paste `AGENTS.md` into a Project's instructions.

## Differences from the Kiro version

- Kiro hooks and `mcp.json` are not converted. gopls MCP in Claude Code: `claude mcp add gopls -- gopls mcp`.
- Agent permissions became a *Guardrails* section in each agent prompt; enforcement in Claude Code comes from `settings.example.json`.
- Mentions of Kiro specs mean "your spec or ticket". The AWS pack is only for AWS projects.
"""


def build_multi_zip():
    skills = read_tree(SKILLS)
    z = Zip(DIST / f"{TOP}.zip")
    add = lambda path, data: z.add(f"{TOP}/{path}", data)  # noqa: E731
    add("INSTALL.md", INSTALL.format(version=VERSION, top=TOP))
    add("AGENTS.md", (ROOT / "AGENTS.md").read_bytes())
    add("LICENSE", (ROOT / "LICENSE").read_bytes())
    add("THIRD_PARTY_NOTICES.md", (ROOT / "THIRD_PARTY_NOTICES.md").read_bytes())
    for rel, data in skills.items():
        add(f"claude-code/.claude/skills/{rel}", data)
        add(f"antigravity/.agents/skills/{rel}", data)
    for fname, ctext, atext in convert_rules():
        add(f"claude-code/.claude/rules/{fname}", ctext)
        add(f"antigravity/.agents/rules/{fname}", atext)
    for name, ctext, wtext in convert_agents():
        add(f"claude-code/.claude/agents/{name}.md", ctext)
        add(f"antigravity/.agents/workflows/{name}.md", wtext)
    add("claude-code/settings.example.json", json.dumps(CLAUDE_SETTINGS, indent=2) + "\n")
    by_skill = {}
    for rel, data in skills.items():
        by_skill.setdefault(rel.split("/", 1)[0], {})[rel] = data
    for skill, files in sorted(by_skill.items()):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as sz:
            for rel, data in files.items():
                info = zipfile.ZipInfo(rel, FIXED_DATE)
                info.compress_type = zipfile.ZIP_DEFLATED
                sz.writestr(info, data)
        add(f"claude-ai-skills/{skill}.zip", buf.getvalue())
    z.close()


# ------------------------------------------------------------------ validation + main
def validate():
    problems = []
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        fm, _ = split_fm(skill_md.read_text(encoding="utf-8").replace("\r\n", "\n"))
        name, desc = fm_get(fm, "name"), fm_get(fm, "description")
        if name != skill_md.parent.name:
            problems.append(f"{skill_md.parent.name}: name '{name}' does not match folder")
        if not desc:
            problems.append(f"{skill_md.parent.name}: missing description")
        if not skill_md.parent.name.startswith("shp-"):
            problems.append(f"{skill_md.parent.name}: missing shp- prefix")
    for f in (ROOT / ".claude-plugin").glob("*.json"):
        json.loads(f.read_text(encoding="utf-8"))
    return problems


def main():
    problems = validate()
    if problems:
        print("validation failed:\n  " + "\n  ".join(problems))
        return 1
    want = generated_files()
    if "--check" in sys.argv:
        have = existing_generated()
        stale = sorted(set(want) ^ set(have)) + sorted(k for k in want if k in have and want[k] != have[k])
        if stale:
            print("generated files are stale, run: python scripts/build.py\n  " + "\n  ".join(stale[:20]))
            return 1
        print(f"ok: {len(want)} generated files up to date, skills valid")
        return 0
    write_generated(want)
    build_kiro_zips()
    build_multi_zip()
    return 0


if __name__ == "__main__":
    sys.exit(main())
