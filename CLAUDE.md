# Job Fit Debate

Read [PROJECT_BRIEF.md](PROJECT_BRIEF.md) for the full context: idea, flow, stack, milestones.

## Working rules

- **Work in small iterations.** Milestones are split into steps, and one step is one commit. Do one step, then stop and wait for the owner before starting the next. This replaces "one milestone means one commit" in the brief.
- **Never run git commands**, not even read-only ones (`status`, `diff`, `log`, `init`, `commit`, `push`). The owner does all git work.
- **After each step**, give a ready-to-paste commit message: Conventional Commits, a subject line plus a short bullet body.
- **Never write secrets** (API keys, DB passwords, connection strings) into any file except the git-ignored `.env`. Keep `.env.example` up to date with empty values and comments.
- Mock mode must make the whole app runnable with **no API keys**. All tests run without network or keys.
- **Don't spend real API money without asking.** Real eval runs need the owner's OK and a cost estimate first.
- Before calling a step done, run the checks that apply to it: tests, linter, type checker. Before calling a milestone done, also start the app and check the feature in the real UI or with real HTTP requests.
- Report results honestly. If something wasn't checked, say so.
