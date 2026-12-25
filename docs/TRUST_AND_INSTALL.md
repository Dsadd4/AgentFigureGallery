# Trust and Install Notes

AgentFigureGallery should be easy to try without hiding what the installer does.

## One-command Install

```bash
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | bash
```

The script installs the gallery and skill wrappers across your detected coding agents (**Codex, Claude Code, Cursor, Antigravity, Gemini CLI, OpenCode, Windsurf**).

It does this:

- clones or updates this repository at `$HOME/AgentFigureGallery`;
- creates `$HOME/AgentFigureGallery/.venv`;
- installs the Python package in editable mode;
- auto-detects installed agent directories (or installs the targets listed in `AFG_AGENT_TARGETS`, default `all`) and refreshes the lightweight `agent-figure-gallery` skill wrapper (`--force` only on that skill subfolder);
- runs `agentfiguregallery doctor` so failures are visible.

It does not do this:

- modify shell startup files;
- upload local data or telemetry;
- install the 16k+ full public reference pack unless you pass `AFG_INSTALL_FULL_PUBLIC=1` or run `agentfiguregallery setup`;
- replace existing global agent configuration outside the `agent-figure-gallery` skill folder.

## First Run

After installing, run:

```bash
~/AgentFigureGallery/.venv/bin/agentfiguregallery first-run --open
```

This creates a starter embedding-plot reference session, opens the local gallery, and prints the bundle command to run after you select examples.

If you activated the virtual environment first, `agentfiguregallery first-run --open` is equivalent.

## Manual Install

```bash
git clone https://github.com/Dsadd4/AgentFigureGallery.git
cd AgentFigureGallery
python -m venv .venv
source .venv/bin/activate
pip install -e .
agentfiguregallery doctor
agentfiguregallery install-skill --target all
```

## Installed Paths

| Item | Default path |
| --- | --- |
| Repository | `$HOME/AgentFigureGallery` |
| Python environment | `$HOME/AgentFigureGallery/.venv` |
| Personal taste memory (git-safe) | `$HOME/.agentfiguregallery/` (`preferences.json`, `taste_profile.json`, `LIVING_STYLE_GUIDE.md`, `approved_gallery/`) |
| Agent skills | `~/.codex/skills`, `~/.claude/skills`, `~/.cursor/skills`, `~/.gemini/config/skills`, `~/.gemini/skills`, `~/.config/opencode/skills`, `~/.codeium/windsurf/skills` (only detected or requested targets) |
| Local sessions | `$HOME/AgentFigureGallery/outputs/reference_sessions` |

## Uninstall

Remove the repository, installed skill wrappers, and (optionally) your personal taste memory:

```bash
rm -rf "$HOME/AgentFigureGallery"
rm -rf "${CODEX_HOME:-$HOME/.codex}/skills/agent-figure-gallery"
rm -rf "${CLAUDE_HOME:-$HOME/.claude}/skills/agent-figure-gallery"
rm -rf "${CURSOR_HOME:-$HOME/.cursor}/skills/agent-figure-gallery"
# Optional: remove personal evolution memory
# rm -rf "$HOME/.agentfiguregallery"
```

If you installed manually somewhere else, remove that checkout and the corresponding skill directory.

## Full Reference Pack

The default checkout includes a small reference pack for smoke tests. The full public pack is larger and is installed only when you run:

```bash
agentfiguregallery setup --pack full-public --manifest-url https://huggingface.co/datasets/dsadd4/AgentFigureGallery/resolve/main/resource_manifest.json
```
