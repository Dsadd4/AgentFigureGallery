# AgentFigureGallery

[![English](https://img.shields.io/badge/lang-English-007ec6.svg)](README.md)
[![简体中文](https://img.shields.io/badge/lang-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-c0392b.svg)](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](pyproject.toml)
[![Release v0.3.0](https://img.shields.io/badge/release-v0.3.0-2563eb.svg)](docs/releases/v0.3.0.md)
[![Full KB](https://img.shields.io/badge/full--public-16k%2B%20references-0f766e.svg)](docs/REMOTE_FULL_VALIDATION.md)
[![Live Showcase](https://img.shields.io/badge/Live%20Showcase-GitHub%20Pages-111827.svg)](https://dsadd4.github.io/AgentFigureGallery/)
[![Hugging Face Dataset](https://img.shields.io/badge/Hugging%20Face-dataset-ffcc00.svg)](https://huggingface.co/datasets/dsadd4/AgentFigureGallery)

**Self-evolving visual taste memory for scientific plotting agents.**  
AgentFigureGallery brings together **16,341 visual figure references** primarily from *Nature* and its sister journals alongside open-source plotting code, learns your personal aesthetic preferences over time, and continuously evolves how **Claude Code, Codex, Cursor, Antigravity, Gemini CLI, OpenCode, and Windsurf** design publication-ready figures. **I believe that when intelligence grows strong enough, intricate algorithms and hand-crafted frameworks may no longer matter — yet curated resources and human preference remain the necessary conditions for AI recursive self-evolution and improvement.**

![Prompt-only to Iteration 3 Self-Evolution Showcase](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_evolution_hero.png?v=3)

> *Input: a 1-sentence plotting request to Claude Code / Codex inside a local data folder → Agent automatically queries 16k refs, loads `~/.agentfiguregallery/` taste memory, writes & runs Python/Matplotlib, and runs `agentfiguregallery inspect` until clean → Output: reproducible script + 300 DPI PNG & editable PDF. Shown above: synthetic data across 3 preference iterations. [Inspect full-resolution plate, evolution trace & reproducible script →](examples/self_evolution_showcase/README.md)*

<details>
<summary><strong>Click to inspect 6 verified isolated blind-run figures across 4 distinct journal layouts (raw CSVs + 1 prompt → 0 manual edits, 0 FIX / 0 WARN)</strong></summary>

Each figure below was generated end-to-end by an isolated coding agent given **only raw synthetic CSV files, 1 natural-language prompt, and public `AgentFigureGallery` (`SKILL.md` + `~/.agentfiguregallery/` + `agentfiguregallery inspect`)** — zero manual code edits.

#### 1. Spatial Transcriptomics (`2+3` Asymmetric 5-Panel Magazine Grid · 3 inspect rounds → `0 FIX / 0 WARN`)
> **Prompt** *(translated verbatim)*: *"Using `AgentFigureGallery` and `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`, read the 6 CSVs in `data/` and build a Nature-style 5-panel spatial transcriptomics figure in an asymmetric `2+3` magazine layout (top 62%/38%: 1,400-cell tissue niche map with ROI box + zoomed ligand-receptor adjacency network; bottom 3 equal panels: tumor-boundary expression gradients, Moran's I SVG screen, and 5×5 niche adjacency Z-score matrix). Run `agentfiguregallery inspect` until clean and export 300 DPI PNG + PDF."*

![Verified Blind Run: Spatial Transcriptomics 2+3 Layout](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_spatial.png?v=4)

#### 2. Neuroscience Electrophysiology (`1+3` Top Full-Width Banner + 3 Bottom Columns · 2 inspect rounds → `0 FIX / 0 WARN`)
> **Prompt** *(translated verbatim)*: *"Using `AgentFigureGallery` and `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`, read the 4 CSVs in `data/` and build a Nature-style `1+3` electrophysiology figure (top full-width Go vs No-Go spike raster + overlaid PSTH; bottom 3 columns: LFP wavelet spectrogram, decision latent-space trajectories, and 8-region circular functional connectome). Run `agentfiguregallery inspect` until clean and export 300 DPI PNG + PDF."*

![Verified Blind Run: Neuroscience 1+3 Layout](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_neuro.png?v=4)

#### 3. Condensed-Matter Quantum Physics (`Hero-Left + 3 Stacked Right Sidebar` · 3 inspect rounds → `0 FIX / 0 WARN`)
> **Prompt** *(translated verbatim)*: *"Using `AgentFigureGallery` and `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`, read the 4 CSVs in `data/` and build an asymmetric `Hero-Left + 3 stacked right sidebar` quantum physics figure (full-height 2D superconducting phase diagram on the left; classifier ROC, stacked phase volume composition bars, and paired annealing $T_c$ slopegraph stacked on the right). Run `agentfiguregallery inspect` until clean and export 300 DPI PNG + PDF."*

![Verified Blind Run: Quantum Physics Hero-Left Layout](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_physics.png?v=4)

#### 4. Genomics &amp; Clinical Translation (`2×2` Wide-Left + Kaplan-Meier Risk Table · 2 inspect rounds → `0 FIX / 0 WARN`)
> **Prompt** *(translated verbatim)*: *"Using `AgentFigureGallery` and `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`, read the 4 CSVs in `data/` and build a Nature-style 4-panel genomics figure (genome-wide Manhattan scan, pathway polar radar, 3-stratum Kaplan-Meier survival curves with bottom number-at-risk table, and differential expression volcano). Run `agentfiguregallery inspect` until clean and export 300 DPI PNG + PDF."*

![Verified Blind Run: Genomics and Clinical Plate](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_genomics.png?v=4)

> More verified blind runs (**ML Scaling IsoFLOPs**, **Electrocatalysis &amp; Operando Raman**) + **Immunology 6-Panel** and **Structural Biology**: [browse all 9 interactive plates with exact prompts on GitHub Pages →](https://dsadd4.github.io/AgentFigureGallery/)

</details>

---

## Why Self-Evolving Taste Memory?

Static prompts produce the same generic plots every time. AgentFigureGallery closes a **continuous 4-layer evolution loop** that gets sharper with every figure you make:

```text
1. Query & Visual Filter   ──▶  Facet + balanced visual filtering over 16,341 public references
2. Like / Reject + Tags    ──▶  Online learning updates source, facet & Pillow visual-signature weights
3. Distill Living Guide    ──▶  Auto-writes ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md (Iteration N)
4. Plot & Post-Plot Loop   ──▶  approve -> Personal Gold Gallery  |  revise -> Permanent Anti-Patterns (Iteration +1)
```

- **Generalizes to unseen figures**: Liking low-saturation, high-density references boosts similar unseen candidates across the entire 16k+ pool—not just the exact ID you clicked.
- **Git-safe persistent memory**: Your personal evolution memory lives in `~/.agentfiguregallery/` (`preferences.json`, `taste_profile.json`, `LIVING_STYLE_GUIDE.md`, `approved_gallery/`), shared across all your paper repos and never overwritten by `git pull`.
- **Remembers what you rejected**: Every rejected style tag or `feedback --verdict revise` is locked into your `Enforced Anti-Patterns` so your agent stops repeating the same visual mistakes.

---

## Quick Install (All Major Coding Agents)

One command clones/updates AgentFigureGallery, creates `.venv`, and auto-installs the skill for every coding agent detected on your machine (**Codex, Claude Code, Cursor, Antigravity, Gemini CLI, OpenCode, Windsurf**):

```bash
# Starter install (fast, lightweight test pack)
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | bash

# One-shot install INCLUDING the full 16,341-reference public KB (auto-falls back to GitHub mirror if needed)
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | env AFG_INSTALL_FULL_PUBLIC=1 bash
```

Or target specific agents explicitly (add `AFG_MIRROR=github-api` on restricted networks):

```bash
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | env AFG_AGENT_TARGETS="claude-code codex cursor antigravity" AFG_INSTALL_FULL_PUBLIC=1 bash
```

| Goal | Command or Link |
| --- | --- |
| First successful local run (3 min) | `~/AgentFigureGallery/.venv/bin/agentfiguregallery first-run --open` |
| Daily Taste Curation (categories + voice critiques) | `agentfiguregallery gallery --daily --serve` |
| Auto-install for all detected agents | `agentfiguregallery install-skill --target all` |
| Install via Awesome Skills | `npx add-skill Dsadd4/AgentFigureGallery` |
| Inspect your Living Style Guide | `agentfiguregallery evolve` |
| Audit any rendered figure (zoomed region crops + checks) | `agentfiguregallery inspect <figure.png>` |
| Live no-install showcase | [GitHub Pages](https://dsadd4.github.io/AgentFigureGallery/) · [Hugging Face Space](https://huggingface.co/spaces/dsadd4/AgentFigureGallery) |
| Review installer safety first | [Trust and Install Notes](docs/TRUST_AND_INSTALL.md) |

---

## Manual Install

```bash
git clone https://github.com/Dsadd4/AgentFigureGallery.git
cd AgentFigureGallery
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
agentfiguregallery doctor
agentfiguregallery install-skill --target all
```

The default install includes the curated minimal pack for instant smoke tests and first runs. To unlock all **16,341 public visual candidates**, run the setup command below.

## Full Public Reference Pool (16k+ Figures)

Download the complete `full-public` pack (with live download speed, resume support, and automatic fallback):

```bash
agentfiguregallery setup --pack full-public --manifest-url https://huggingface.co/datasets/dsadd4/AgentFigureGallery/resolve/main/resource_manifest.json
```

**China / restricted network fallback** (uses GitHub Release API manifest or a custom mirror):

```bash
agentfiguregallery setup --pack full-public --mirror github-api
```

You can also install the full pack during bootstrap:

```bash
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | env AFG_INSTALL_FULL_PUBLIC=1 bash
```

![AgentFigureGallery candidate counts by plot type](https://dsadd4.github.io/AgentFigureGallery/assets/agentfiguregallery-scale-overview.png)

---

## Self-Evolving Workflow

### 1. Browse & Teach Your Taste in the Browser Gallery

```bash
agentfiguregallery gallery --plot-type embedding_plot --min-quality 40 --visual-filter balanced --limit 50 --serve
# Open http://127.0.0.1:8765/
```

![AgentFigureGallery dynamic demo](docs/assets/agentfiguregallery-demo.gif)

In the browser gallery:
- Click **Like / Select / Reject / G Like / G Reject**, optionally toggling one-click reason tags (`+ Clean palette`, `+ High density`, `+ Zoom detail`, `- Harsh colors`, `- Label overlap`, `- Heavy grid`).
- Watch the top **Evolution Bar (`Iteration N`)** update in real time and click **Living Style Guide** to inspect the distilled rules your agent will follow.
- Every unseen candidate card shows a **Taste Score badge** explaining why it matches your evolving visual preferences.

### 2. Export Evolved Reference Bundle for Your Agent

```bash
agentfiguregallery bundle --session <session_id>
```

Exports `outputs/reference_sessions/<session_id>/export_bundle/reference_bundle.json`, automatically linking your `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`, learned anti-patterns, and approved personal anchors.

### 3. Close the Loop After Plotting (Keep Evolving!)

After your coding agent generates a figure, feed your verdict back so the next generation is even closer to your exact standard:

```bash
# Loved the figure? Archive it + its script as a top-priority Personal Gold Anchor:
agentfiguregallery feedback --figure fig1.png --verdict approve --plot-type multi_panel_figure --code plot_fig1.py --reason "Clean hierarchy and zoom inset"

# Needs revision? Lock the critique into Enforced Anti-Patterns (Iteration +1):
agentfiguregallery feedback --figure fig1_draft.png --verdict revise --plot-type multi_panel_figure --tags label_overlap too_sparse --reason "Do not place cluster labels on top of dense scatter points"
```

### Personal Memory Storage (`~/.agentfiguregallery/`)

All learned preferences stay outside the git repository so `git pull` never conflicts or overwrites your taste memory (override with `AFG_PROFILE_DIR=/path/to/lab-profile` for shared lab profiles):

```text
~/.agentfiguregallery/
├── preferences.json         # Cross-session likes, rejects, and reason tags
├── taste_profile.json       # Online-learned source, facet, library & visual signature weights
├── LIVING_STYLE_GUIDE.md    # Auto-distilled rules read by coding agents before plotting
└── approved_gallery/        # Your approved gold-standard figures & scripts
```

---

## Multi-Agent Support

Install personal skill wrappers for any supported agent:

```bash
agentfiguregallery install-skill --target all            # auto-detect installed agents
agentfiguregallery install-skill --target claude-code    # ~/.claude/skills
agentfiguregallery install-skill --target codex          # ~/.codex/skills
agentfiguregallery install-skill --target cursor         # ~/.cursor/skills
agentfiguregallery install-skill --target antigravity    # ~/.gemini/config/skills
agentfiguregallery install-skill --target gemini-cli     # ~/.gemini/skills
agentfiguregallery install-skill --target opencode       # ~/.config/opencode/skills
agentfiguregallery install-skill --target windsurf       # ~/.codeium/windsurf/skills
agentfiguregallery install-cursor-rule --project /path/to/your-project
```

Then tell your coding agent:

```text
Read the agent-figure-gallery skill and my ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md, then use AgentFigureGallery before writing publication figure code.
```

---

## Plot-Type Smoke Examples

Ask your agent to verify the installed skill across all 10 plot types:

![AgentFigureGallery plot-type smoke examples](examples/plot_type_examples/figures/agentfiguregallery_plot_type_examples_preview.png)

End-to-end runnable examples:
- **[Self-Evolution Showcase (Prompt-only → Iteration 3)](examples/self_evolution_showcase/README.md)**
- [Generated embedding plot from a reference bundle](examples/generated_embedding_plot/README.md)
- [Before/after benchmark](examples/before_after_benchmark/README.md)
- [All 10 plot-type smoke examples](examples/plot_type_examples/)

## Extend & Community Packs

AgentFigureGallery can grow after install via `ExtendAgent/README.md` or community packs under `community_pool/`. See [Community Packs](docs/COMMUNITY_PACKS.md) and [Taxonomy & Visual Filtering](docs/TAXONOMY_AND_QUALITY.md).

## Docs

- `docs/releases/v0.2.0.md`: v0.2.0 self-evolving taste memory release notes.
- `docs/TAXONOMY_AND_QUALITY.md`: multi-axis facets and balanced visual filtering rules.
- `docs/HUMAN_PREFERENCE_LOOP.md`: preference semantics and bundle contract.
- `docs/AGENT_QUICKSTART.md`: minimal instructions for coding agents.
- `docs/TRUST_AND_INSTALL.md`: exact installer behavior and uninstall guide.
- `docs/COMMUNITY_PACKS.md`: community contribution schemas and review gates.
- `docs/REMOTE_FULL_VALIDATION.md`: 16,341-candidate public pool validation and counts.

## Community & Contact

- **Questions, suggestions & showcases**: join [GitHub Discussions](https://github.com/Dsadd4/AgentFigureGallery/discussions) (share your evolved figures in **Show and tell**).
- **Direct contact**: maintained by **Yifan Li ([Dsadd4](https://github.com/Dsadd4))**, PhD in Data Science. Questions, suggestions, and research or publication-figure collaborations are always welcome at **yifanliscn@gmail.com**.

---

Maintained by **Yifan Li ([Dsadd4](https://github.com/Dsadd4))** · MIT License.
