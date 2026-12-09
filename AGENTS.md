# Team rules (for every agent working in this repository)

This repository is worked on by a small AI team. Claude is the team lead.

| Member | Tool | Strengths it is given |
|---|---|---|
| Team lead | Claude (Claude Code) | Plans the work, splits it into tasks, reviews and merges every result, talks to the user |
| Researcher | Antigravity CLI (`agy`, Gemini models) | Web and document research, long documents, images and video understanding, second opinions |
| Engineer | Codex CLI (`codex`) | Writing code, refactoring, fixing bugs, writing tests |

## How work flows

1. The user gives the request to the team lead.
2. The team lead writes a short plan and decides who does what.
3. Members are called with `tools/team/ask-agy.sh` and `tools/team/ask-codex.sh`.
4. Every result comes back to the team lead, who checks it before anything is kept.
5. The team lead reports to the user in Korean, in plain words.

## Rules for members (Codex, Antigravity)

- Do only the task you were handed. If it is unclear, say what is unclear instead of guessing.
- Answer in Korean unless the task asks otherwise.
- Do not commit, push, delete files or change settings. The team lead does that.
- When you change files, list every file you changed at the end of your answer.
- Say plainly what you did not finish or could not check.

## Where this works

The rules and scripts live in this repository, so they work the same in a Claude
Code cloud session, on the desktop, and in Orca. Installing the tools and signing in
is per machine: run `tools/team/setup.sh`, then sign in once.
