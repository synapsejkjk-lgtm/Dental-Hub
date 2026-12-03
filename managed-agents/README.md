# Ascend Clinic Growth: Claude agents (Claude Console / Managed Agents)

Seven specialised agents that run the back office: reports, audits, research and onboarding.
They run on **Claude Managed Agents**: Anthropic hosts the agent loop and a sandbox per run. It is in beta and bills
session runtime on top of tokens; session history is kept until deleted. The live patient conversations stay in Make
and the inbox; these agents **advise** and never message patients or change records.

| Agent | What it does | Runs | Web | Needs Ascend data |
|---|---|---|---|---|
| Morning Briefing | One-page action list per clinic: callbacks, hot leads, today's consults, paused chats, unsigned plans | Mon-Sat 07:25 | No | Yes |
| Conversation QA & Compliance Auditor | Audits the day's chats for GDC / ASA-CAP / FCA compliance, accuracy, missed bookings, tone; score + 3 fixes | Nightly 21:40 | No | Yes |
| Knowledge Base Curator | Turns unanswered questions into FAQ drafts ready to paste into Knowledge | Mondays 08:10 | No | Yes |
| Monthly Report Writer | Narrative commentary + 3 recommendations for each clinic's monthly report | 1st of month 08:15 | No | Yes |
| Ad & Landing Page Compliance Checker | Pass/fix report and compliant rewrites for ad copy or a landing page URL | On request | Reads pages | No |
| Local Market Researcher | Competitor offers, prices, finance, reviews; positioning gaps; 3 compliant campaign ideas | On request or weekly | Search + read | Clinic list/addresses |
| New Clinic Onboarding Builder | Drafts a new clinic's knowledge base, landing-page fields and go-live checklist from its website | On request | Search + read | No |

All use `claude-opus-5-5` (the most capable current Opus). You can switch a scheduled agent to a cheaper model later by
editing `model:` in its file. Times are Europe/London; runs can start up to ~9 minutes late (Anthropic spreads load).

## Files
```
agents/*.md                 # one agent each: frontmatter = config, body = its instructions (system prompt)
environments/ascend-ops.yaml   # sandbox that can only reach the Ascend data API
environments/ascend-web.yaml   # sandbox with internet access (compliance checker, researcher, onboarding)
vaults/ascend.yaml          # holds the data-API key (added in Console, never in a file)
deployments/*.yaml          # schedules for the 4 automatic agents, each with a quality rubric
```

## Before the agents can read data
1. **Data API.** The data agents call `https://dental-hub-inbox.lovable.app/api/public/agent/...` (clinics, leads,
   metrics, knowledge, knowledge-gaps). **Live.** Read-only, protected by its own key (`x-agent-key` = the inbox
   secret `ASCEND_DATA_KEY`). Agents get first names and lead keys only (never phone, email or full name); phone
   numbers, emails and plan links in conversations are blanked; every call is logged in Activity as
   `agent_api_read`. Returns 503 until the secret is set, 401 for a wrong key.
2. **Key in a vault.** In Console → Managed Agents → Vaults, create "Ascend Clinic Growth" (or apply
   `vaults/ascend.yaml`) and add an **environment variable** credential:
   - secret name `ASCEND_DATA_KEY`, value = the data API key
   - allowed host `dental-hub-inbox.lovable.app`, inject into **headers** only
   The sandbox only ever sees a placeholder; Anthropic swaps in the real key when the request leaves.
3. Vault ID `vlt_011ChY7XkBX2z33Ejhzgw6F5` is already set in `vault_ids` in each file in `deployments/`.

## Create them
**Option A: Claude Console (no terminal).** platform.claude.com → Managed Agents → Agents → New agent. For each file
in `agents/`: copy the `name`, `description` and `model`, paste everything below the second `---` as the system
prompt, and set tools as listed (agent toolset on; web fetch / web search on only where the table says). Create the two
environments with the same settings, then add the four schedules (Deployments) with the cron, timezone, description
and rubric from `deployments/`.

**Option B: `ant` CLI (recommended; keeps everything version-controlled).**
```bash
ant auth login
```
```bash
ant apply --dry-run -v agents/*.md environments/*.yaml vaults/ascend.yaml deployments/*.yaml
```
```bash
ant apply agents/*.md environments/*.yaml vaults/ascend.yaml deployments/*.yaml
```
Commit the `claude-lock.json` it writes. Re-run `ant apply` after editing any file to update the agent. Create the
deployments paused (or pause them in Console) until a manual test run looks right.

## Using the on-request agents
Start a session in Console with the agent and its environment, then send the task, e.g.
"Check this ad: <copy>, landing page https://dental-hub-patient.lovable.app/l/demo-smile-studio/full-arch" or
"Onboard Bright Smile Dental, website https://…". Reports appear in the session's outputs.

## Ideas for later
- Deliver reports automatically (email to the clinic or a link in the inbox) instead of collecting them from Console.
- A "Growth Ops lead" agent that coordinates the others as subagents.
- An Ad Spend Importer once Google Ads / Meta ad accounts are connected.
