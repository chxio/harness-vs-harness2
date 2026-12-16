"""Harness files: check them, and install them where Claude Code looks for them."""
import re
import shutil
from pathlib import Path

CORE = ("system_prompt", "guardrails", "memory", "tool_guidance")
MAX_BYTES = 60_000


def _clean_front_matter(text, allowed):
    """Keep only harmless keys, so an edited harness cannot switch model, add hooks or
    give itself more permissions."""
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not match:
        return None
    kept = [line for line in match[1].splitlines() if line.split(":")[0].strip() in allowed
            and not line.startswith((" ", "\t"))]
    if not {"name", "description"} <= {line.split(":")[0].strip() for line in kept}:
        return None
    return "---\n" + "\n".join(kept) + "\n---\n" + match[2]


def normalise(src, dest):
    """Copy a harness, dropping anything that is not a known component. Returns what was dropped."""
    src, dest, dropped, total = Path(src), Path(dest), [], 0
    dest.mkdir(parents=True)
    for file in sorted(p for p in src.rglob("*") if p.is_file() and not p.is_symlink()):
        rel = file.relative_to(src)
        parts = rel.parts
        if "__pycache__" in parts:
            continue
        try:
            text = file.read_text(encoding="utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError:
            dropped.append(str(rel))
            continue
        if len(parts) == 1 and rel.suffix == ".md" and rel.stem in CORE:
            pass
        elif len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
            text = None if "!`" in text else _clean_front_matter(text, {"name", "description"})
        elif len(parts) == 2 and parts[0] == "subagents" and rel.suffix == ".md":
            text = _clean_front_matter(text, {"name", "description", "tools"})
        elif not (len(parts) == 2 and parts[0] == "scripts" and rel.suffix == ".py"):
            text = None
        total += len(text.encode()) if text else 0
        if text is None or total > MAX_BYTES:
            dropped.append(str(rel))
            continue
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        (dest / rel).write_text(text, encoding="utf-8", newline="\n")
    return dropped


def install(harness, workspace):
    harness, workspace = Path(harness), Path(workspace)
    titles = {"system_prompt": "Role", "guardrails": "Guardrails", "memory": "Lessons",
              "tool_guidance": "Tools"}
    parts = [f"# {titles[n]}\n\n{(harness / f'{n}.md').read_text(encoding='utf-8').strip()}\n"
             for n in CORE if (harness / f"{n}.md").exists()]
    (workspace / "CLAUDE.md").write_text("\n".join(parts), encoding="utf-8", newline="\n")
    for name, target in (("skills", ".claude/skills"), ("subagents", ".claude/agents"),
                         ("scripts", ".harness/scripts")):
        if (harness / name).is_dir():
            shutil.copytree(harness / name, workspace / target, dirs_exist_ok=True)
