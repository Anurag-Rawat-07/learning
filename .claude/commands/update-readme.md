---
description: Bring README.md and COMMANDS.md in line with the current state of the code
---

1. Read `README.md`, `COMMANDS.md`, `docs/PROGRESS.md`, `Makefile`, `pyproject.toml`,
   `.env.example` and `src/frugalia/config.py`.
2. Update README.md only where it is out of date:
   - **Status**: which milestones are done (from PROGRESS.md / ROADMAP.md).
   - **Commands**: only list commands that work today; move others under "(after activation)".
   - **Configuration**: every env var in `.env.example` / Settings with default and meaning.
   - **Project layout**: matches the real tree.
3. Update `COMMANDS.md` the same way (mark which commands are active).
4. Show the diff summary to the owner. Never commit, never run git commands that change state.
