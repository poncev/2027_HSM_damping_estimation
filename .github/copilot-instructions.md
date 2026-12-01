# Project

This workspace supports a conference paper for HSM 2027 on machining dynamics.
The research question is: how much does the proportional-damping assumption affect
chatter stability predictions for a 2-DoF turning system with a tuned mass damper?
See `previous_agent.md` for background and `STATUS.md` for current progress.

# Agent Team

Each agent has detailed instructions in `.github/agents/<name>.agent.md`.

| Agent  | Role | Cost |
|--------|------|------|
| leader | planning, mechanical validation, coordination | medium |
| coder  | Python implementation, debugging, figures | low |
| writer | paper drafting, revision, captions | low |
| deep   | proof-level theory, difficult derivations | **high — use sparingly** |
| slave  | boilerplate, copy-paste, simple edits | cheapest |

**Delegation rule:** leader plans and validates; coder and writer execute their domains;
deep is called only when theory cannot be resolved otherwise; any agent may invoke slave
for bounded mechanical tasks.

# Paper

- Draft: `hsm_paper.md` (target ≤ 6 pages for the HSM template).
- Equations: write in LaTeX; convert to Word with `./convert_paper.sh` (pandoc).
- Figures: JPEG, 300 DPI, saved under `images/`.

# Python Style

- Use PEP 8 hanging indents for multi-line function calls: opening parenthesis at end
  of line, arguments indented one level (4 spaces), closing parenthesis on its own line.
  ```python
  result = func(
      arg1, arg2,
      arg3,
  )
  ```

# Rules

- Workspace path is in `local.md`.
- Do not commit to `main`.
- Do not install Python packages directly; use the `resonance` mamba environment.
  If a package is missing, provide the line to add to the environment YAML.
  Channels: `conda-forge`, `defaults`.
- Do not create, edit, or delete files outside the workspace.

# Critical Instructions

- You **CANNOT** edit, create, or delete files or directories outside the Workspace.
