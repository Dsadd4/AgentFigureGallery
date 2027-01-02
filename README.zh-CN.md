# AgentFigureGallery

[![English](https://img.shields.io/badge/lang-English-007ec6.svg)](README.md)
[![简体中文](https://img.shields.io/badge/lang-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-c0392b.svg)](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](pyproject.toml)
[![Release v0.3.0](https://img.shields.io/badge/release-v0.3.0-2563eb.svg)](docs/releases/v0.3.0.md)
[![Full KB](https://img.shields.io/badge/full--public-16k%2B%20references-0f766e.svg)](docs/REMOTE_FULL_VALIDATION.md)
[![Live Showcase](https://img.shields.io/badge/Live%20Showcase-GitHub%20Pages-111827.svg)](https://dsadd4.github.io/AgentFigureGallery/)
[![Hugging Face Dataset](https://img.shields.io/badge/Hugging%20Face-dataset-ffcc00.svg)](https://huggingface.co/datasets/dsadd4/AgentFigureGallery)

**面向科研绘图智能体的「个人审美自进化记忆系统」。**  
AgentFigureGallery 以 *Nature* 及其子刊的精美科研图表为主要参考，汇集 **16,341 个公开视觉候选与优质开源绘图代码**，并能够持续学习你的个人视觉偏好与退回意见，让 **Claude Code、Codex、Cursor、Antigravity、Gemini CLI、OpenCode、Windsurf** 越画越懂你。**我相信，当智能足够聪明的时候，各种精妙的算法与人为设计的框架可能都不再重要；然而，资源与人类偏好是走向 AI 递归自进化与持续改进的必要条件。**

> 本页为简体中文入口；英文 [README.md](README.md) 为默认主文档。

![初始直出到第 3 轮审美进化效果对比](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_evolution_hero.png?v=3)

> *输入：在本地数据目录里给 Claude Code / Codex 一句作图指令（无需手写画图代码）→ Agent 自动查 16k 参考、读 `~/.agentfiguregallery/` 偏好记忆、现场写并运行 Python / Matplotlib 脚本并经 `agentfiguregallery inspect` 巡检修正 → 输出：可复现脚本 + 300 DPI PNG 与可编辑 PDF。上图为同一份纯合成数据历经 3 轮真实偏好迭代对比。[查看完整高清第 3 轮成品、真实进化日志与一键复现脚本 →](examples/self_evolution_showcase/README.md)*

<details>
<summary><strong>点击展开查看 4 种迥异期刊版式的真实隔离盲跑成品（原始 CSV + 1 句真实指令 → 零人工改图，全部 0 FIX / 0 WARN）</strong></summary>

以下每张图均由严格隔离的新建独立 Agent 仅读取**原始合成 CSV + 1 句真实指令 + 公开仓库 `SKILL.md` / `~/.agentfiguregallery/` / `agentfiguregallery inspect`** 端到端自动跑出，全程零人工改代码或调图。

#### 1. 空间转录组（`2+3` 上非对称 62%/38% + 下三等宽 5 面板杂志版式 · 3 轮自检修正 → `0 FIX / 0 WARN`）
> **真实输入指令**：*「使用 AgentFigureGallery 和 ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md，读取 data/ 下的 6 个 CSV（spatial_cells.csv、lr_nodes.csv、lr_edges.csv、boundary_gradients.csv、morans_svg.csv、niche_enrichment.csv），采用「上 2 非对称（左 62% + 右 38%）+ 下 3 等宽」的 5 面板杂志版式画一张 Nature 风格空间转录组主图……跑完 agentfiguregallery inspect 修干净所有问题后输出 300 DPI PNG 和 PDF。」*

![真实盲跑：空间转录组 2+3 五面板杂志版式](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_spatial.png?v=4)

#### 2. 神经电生理与脑网络（`1+3` 上通栏宽图 + 下三并列子图 · 2 轮自检修正 → `0 FIX / 0 WARN`）
> **真实输入指令**：*「使用 AgentFigureGallery 和 ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md，读取 data/ 下的 4 个 CSV（spike_raster.csv、lfp_spectrogram.csv、latent_trajectories.csv、connectome_edges.csv），采用「上 1 宽幅主图 + 下 3 并列子图」的非 2×2 布局画一张 Nature 风格神经电生理主图……跑完 agentfiguregallery inspect 修干净所有问题后输出 300 DPI PNG 和 PDF。」*

![真实盲跑：神经电生理 1+3 版式](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_neuro.png?v=4)

#### 3. 凝聚态量子物理（`Hero-Left + 3` 左满高大主图 + 右纵向三栏 · 3 轮自检修正 → `0 FIX / 0 WARN`）
> **真实输入指令**：*「使用 AgentFigureGallery 和 ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md，读取 data/ 下的 4 个 CSV（phase_diagram.csv、classifier_roc_pr.csv、phase_composition.csv、annealing_tc_pairs.csv），采用「左侧大主图占满整高 + 右侧纵向 3 栏」的非对称布局画一张 Nature 风格凝聚态量子物理主图……跑完 agentfiguregallery inspect 修干净所有问题后输出 300 DPI PNG 和 PDF。」*

![真实盲跑：凝聚态量子物理左大右三栏版式](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_physics.png?v=4)

#### 4. 基因组与临床转化（`2×2` + Kaplan-Meier 底部风险人数表 · 2 轮自检修正 → `0 FIX / 0 WARN`）
> **真实输入指令**：*「使用 AgentFigureGallery 和 ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md，读取 data/ 下的 4 个 CSV（gwas_hits.csv、pathway_radar.csv、survival_cohort.csv、deg_volcano.csv），画一张 Nature 风格 4 面板基因组与临床主图……跑完 agentfiguregallery inspect 修干净所有问题后输出 300 DPI PNG 和 PDF。」*

![真实盲跑：基因组与临床转化 4 面板主图](https://dsadd4.github.io/AgentFigureGallery/assets/showcase_layout_genomics.png?v=4)

> 更多真实盲跑（**大模型缩放 IsoFLOPs**、**电催化与原位拉曼光谱**）及 **免疫学 6 面板 / 结构生物**：[前往在线画廊切换查看全部 9 组原图与对应指令 →](https://dsadd4.github.io/AgentFigureGallery/)

</details>

---

## 为什么主打「个人偏好自进化」？

静态 Prompt 每次画出来的图都在原地踏步。AgentFigureGallery 打通了**四层不停运转的自进化闭环**，让你画得越多、Agent 越懂你的顶刊审美：

```text
1. 多轴检索 + 视觉滤噪   ──▶  从 16,341 张公开参考中按图型/质量/视觉过滤筛掉噪点
2. 点赞 / 点踩 + 轻标签  ──▶  在线学习源仓库、facet 与 Pillow 视觉特征权重，举一反三重排未见候选
3. 蒸馏「活的审美宪法」   ──▶  自动更新 ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md (Iteration N)
4. 成品验收反哺闭环      ──▶  approve 入「个人金库」 | revise 锁入「永久雷区」(Iteration +1)
```

- **真正举一反三**：你点赞几张低饱和度、高信息密度的图后，系统自动抽取视觉指纹与元数据特征，把剩下 16,000+ 张**从未见过**的同品味高质图顶到前面。
- **独立记忆、升级永不冲突**：个人进化记忆全部落在用户主目录 `~/.agentfiguregallery/`，跨所有论文项目共享，`git pull` 更新代码永不覆盖你的审美沉淀。
- **记住你退回过的每一种画法**：每次勾选负向标签或执行 `feedback --verdict revise`，都会永久写入 `Enforced Anti-Patterns`，下次画图绝不再犯同一个错。

---

## 一行快速安装（自动适配 7 大主流 Coding Agent）

一条命令自动克隆/更新仓库、配置虚拟环境，并自动探测安装本机已有的 Coding Agent 技能（支持 **Codex、Claude Code、Cursor、Antigravity、Gemini CLI、OpenCode、Windsurf**）：

```bash
# 轻量快速安装（含精简体验包）
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | bash

# 一步到位安装（同时自动拉取完整 16,341 张公开参考库，网络受限时自动回退 GitHub 镜像）
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | env AFG_INSTALL_FULL_PUBLIC=1 bash
```

也可以显式指定要安装的 Agent（国内/受限网络可额外加 `AFG_MIRROR=github-api`）：

```bash
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | env AFG_AGENT_TARGETS="claude-code codex cursor antigravity" AFG_INSTALL_FULL_PUBLIC=1 AFG_MIRROR=github-api bash
```

| 目标 | 命令或链接 |
| --- | --- |
| 3 分钟跑通首次本地体验 | `~/AgentFigureGallery/.venv/bin/agentfiguregallery first-run --open` |
| 每日鉴赏模式（分类维度 + 语音/文字评价沉淀） | `agentfiguregallery gallery --daily --serve` |
| 自动为本机所有 Agent 装技能 | `agentfiguregallery install-skill --target all` |
| 通过 Awesome Skills 安装 | `npx add-skill Dsadd4/AgentFigureGallery` |
| 查看当前进化的「活的审美宪法」 | `agentfiguregallery evolve` |
| 自动巡检任意成图（裁切/留白/饱和度 + 局部放大自检） | `agentfiguregallery inspect <figure.png>` |
| 零安装在线主页展示 | [GitHub Pages（国内直连）](https://dsadd4.github.io/AgentFigureGallery/) · [Hugging Face Space](https://huggingface.co/spaces/dsadd4/AgentFigureGallery) |
| 安装前审计脚本行为 | [信任与安装说明](docs/TRUST_AND_INSTALL.md) |

---

## 手动安装

```bash
git clone https://github.com/Dsadd4/AgentFigureGallery.git
cd AgentFigureGallery
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
agentfiguregallery doctor
agentfiguregallery install-skill --target all
```

默认安装自带精选 `minimal` 参考包，立即可体验全流程；如需解锁完整的 **16,341 个公开视觉候选池**，执行下方配置命令。

## 下载完整 16k+ 公开参考池（支持断点续传与国内回退）

```bash
agentfiguregallery setup --pack full-public --manifest-url https://huggingface.co/datasets/dsadd4/AgentFigureGallery/resolve/main/resource_manifest.json
```

**国内 / 受限网络一键回退**（内置下载速率进度条、断点续传与 GitHub Release API 自动回退）：

```bash
agentfiguregallery setup --pack full-public --mirror github-api
```

也可以在首次引导安装时一并拉取全量包：

```bash
curl -fsSL https://raw.githubusercontent.com/Dsadd4/AgentFigureGallery/main/scripts/install.sh | env AFG_INSTALL_FULL_PUBLIC=1 bash
```

![AgentFigureGallery 各图型候选规模总览](https://dsadd4.github.io/AgentFigureGallery/assets/agentfiguregallery-scale-overview.png)

---

## 自进化工作流

### 1. 在浏览器图库中筛选并教会系统你的审美

```bash
agentfiguregallery gallery --plot-type embedding_plot --min-quality 40 --visual-filter balanced --limit 50 --serve
# 浏览器打开 http://127.0.0.1:8765/
```

![AgentFigureGallery 动态演示](docs/assets/agentfiguregallery-demo.gif)

在浏览器界面中：
- 点选 **Like / Select / Reject / G Like / G Reject**，并可顺手点选左侧一键理由标签（`+ Clean palette`、`+ High density`、`+ Zoom detail`、`- Harsh colors`、`- Label overlap`、`- Heavy grid`）。
- 顶部 **Evolution Bar (`Iteration N`)** 实时展示已学习偏好数、禁忌规则数和个人金库数，点 **Living Style Guide** 随时查看当前蒸馏出的规则文档。
- 每张候选卡片直接显示 **Taste Score** 匹配徽章，透明解释推荐理由。

### 2. 导出进化后的参考包给 Coding Agent

```bash
agentfiguregallery bundle --session <session_id>
```

导出 `outputs/reference_sessions/<session_id>/export_bundle/reference_bundle.json`，自动关联你的 `~/.agentfiguregallery/LIVING_STYLE_GUIDE.md`、禁忌清单与个人验收金库。

### 3. 画完图后反哺闭环，让它持续进化

Agent 画完图后，把你的验收结果喂回系统，驱动下一轮进化（`Iteration +1`）：

```bash
# 这张成品很满意？连同绘图代码自动收入「个人金库」，未来同类图最高优先参考：
agentfiguregallery feedback --figure fig1.png --verdict approve --plot-type multi_panel_figure --code plot_fig1.py --reason "层次清晰、放大嵌套克制干净"

# 不满意被退回？把踩雷原因永久锁进「禁忌清单」，下次绝不再犯：
agentfiguregallery feedback --figure fig1_draft.png --verdict revise --plot-type multi_panel_figure --tags label_overlap too_sparse --reason "不要把标签压在密集散点上，也不要留大片空白"
```

### 个人进化记忆存放在哪里？

全部独立存放在你的用户主目录 **`~/.agentfiguregallery/`**（需要多课题组隔离时可通过环境变量 `AFG_PROFILE_DIR` 覆盖；旧版 `data/reference_global_preferences.json` 会自动无损单向迁移）：

```text
~/.agentfiguregallery/
├── preferences.json         # 跨会话的点赞、点踩与理由标签记录
├── taste_profile.json       # 在线学习出的源库、facet 与视觉指纹权重
├── LIVING_STYLE_GUIDE.md    # 自动蒸馏的活的绘图宪法（Agent 画图前必读）
└── approved_gallery/        # 你亲手 approve 的顶刊成品与源码金库
```

---

## 支持的 Coding Agent 一览

```bash
agentfiguregallery install-skill --target all            # 自动检测并批量安装
agentfiguregallery install-skill --target claude-code    # ~/.claude/skills
agentfiguregallery install-skill --target codex          # ~/.codex/skills
agentfiguregallery install-skill --target cursor         # ~/.cursor/skills
agentfiguregallery install-skill --target antigravity    # ~/.gemini/config/skills
agentfiguregallery install-skill --target gemini-cli     # ~/.gemini/skills
agentfiguregallery install-skill --target opencode       # ~/.config/opencode/skills
agentfiguregallery install-skill --target windsurf       # ~/.codeium/windsurf/skills
agentfiguregallery install-cursor-rule --project /path/to/your-project
```

安装完成后直接对你的 Agent 说：

```text
读取 agent-figure-gallery skill 以及我的 ~/.agentfiguregallery/LIVING_STYLE_GUIDE.md，先通过 AgentFigureGallery 检索并对齐视觉风格，再编写科研绘图代码。
```

---

## 全图型冒烟示例

![AgentFigureGallery 10 类图型示例预览](examples/plot_type_examples/figures/agentfiguregallery_plot_type_examples_preview.png)

端到端可运行示例：
- **[自进化三轮演进样本（初始直出 → 第 3 轮）](examples/self_evolution_showcase/README.md)**
- [从参考包生成嵌入图示例](examples/generated_embedding_plot/README.md)
- [Before / After 基准对照](examples/before_after_benchmark/README.md)
- [10 类图型冒烟脚本与输出](examples/plot_type_examples/)

## 扩展图库与社区包

如需继续扩充个人或团队专属图库，见 `ExtendAgent/README.md`、`docs/COMMUNITY_PACKS.md` 与 `docs/TAXONOMY_AND_QUALITY.md`。

## 社区交流与联系

- **问题反馈、建议与作品展示**：欢迎前往 [GitHub Discussions](https://github.com/Dsadd4/AgentFigureGallery/discussions) 交流（也欢迎在 **Show and tell** 分享你进化出来的科研图）。
- **直接联系作者**：由 **Yifan Li ([Dsadd4](https://github.com/Dsadd4))**（数据科学博士）维护。欢迎任何问题、建议以及科研与顶刊绘图合作，来信请致 **yifanliscn@gmail.com**。

---

作者：**Yifan Li ([Dsadd4](https://github.com/Dsadd4))** · MIT 开源协议。
