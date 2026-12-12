# Rules for every agent working on Sofyana (Claude, Gemini, Codex, people)

## The production server is shared: one agent at a time

Server: `root@167.99.191.223`, app in `/opt/sofyana-v2`, service `sofyana`.
Anything that changes the server (push to `prod`, migrate, restart, edit files,
management commands that write to the database) happens **only while you hold
the server lock**. Read-only looks (`sofyana-work status`, `git log`, `journalctl`)
need no lock.

1. Pick an agent id once per session, e.g. `claude-3f9a1c`, `gemini-7b20de`, `codex-51e0aa`.
2. Look, then take:
   ```
   ssh root@167.99.191.223 sofyana-work status
   ssh root@167.99.191.223 sofyana-work take <id> <minutes> "what you will do"
   ```
   If it says BUSY: **stop**, tell the person you work for who holds it and
   until when, and wait. Never break someone else's lock unless that person
   tells you to (`sofyana-work break <who> <reason>`).
3. Push and deploy:
   ```
   git push -o agent=<id> prod <branch>          # master is never pushed directly
   ssh root@167.99.191.223 sofyana-work deploy <id> <branch>
   ```
   `deploy` backs up the database to /root, fast-forwards master, migrates,
   collects static files and restarts. It refuses anything that is not a
   fast-forward of what is live: rebase onto the live commit, never force.
4. Leave notes for long jobs: `sofyana-work note <id> "ingesting samples"`;
   `sofyana-work extend <id> 30` if you need more time.
5. Free it as soon as you are done, with a summary:
   `ssh root@167.99.191.223 sofyana-work free <id> "deployed abc123: ..."`

The history of all server work is in `/var/lib/sofyana-work/SERVER_WORK.md`
on the server (`sofyana-work status` shows the last entries). The helper and
the git hook live in `ops/` in this repo.

## Other standing rules

- Before deploying, check `git log` on the server: never undo someone else's
  deployed commits. Pull/rebase on top of them.
- Never log in as a real user on prod; use a throwaway account and delete it.
- After a prod deploy, push the same commit to GitHub `master` (fast-forward
  only, after checking the new commits contain no secrets).
- Never write passwords, tokens or keys into the repo, notes or logs.
- French subject upgrade: the plan is `upgrades.md` §5 (authoritative over the
  original design doc and earlier sections). Follow its phase order and stop points.
