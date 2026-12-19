# Paired PC Work Sessions

## Set up one owner and one plan

- Read the paired device guidance for that platform before the first command of the session, then call `device.list` and `device.describe` once to confirm the device is reachable and which commands it actually advertises.

- Give the whole session to one owner. Never let several subagents drive the same computer, browser window or tab at once, because they steal focus from each other and multiply approval prompts.

- Write the full step list before touching the computer, including which tabs and windows stay open at the end and which step needs the user in person, such as a sign-in, signature or identity check.

- Batch related actions into the fewest `device.invoke` calls the command schema allows. A long run of small invokes is what turns into a pile of approval cards the user cannot answer while busy.

## Act without spamming approvals

- Send one harmless read first when reachability or permission is in doubt, and only start the mutating steps once that read succeeds.

- Stop after the first failed or unanswered approval for a step. Report that step as blocked once, name what the user needs to approve, and keep every other thread of work moving instead of retrying the same invoke.

- Never repeat an invoke whose outcome is unknown until you have read the current state. A timed out click may already have landed, and repeating it can submit, close or delete twice.

- Treat a blocked app, a missing command or a denied permission as a limit to report, not a puzzle to route around with a different command that reaches the same protected place.

## Verify the end state you claim

- Observe the computer again after acting and compare it with the plan, window by window and tab by tab, before saying anything is closed, open, filled or submitted.

- Claim only what the observation shows. Say which named tabs remain open and which named step is still waiting on the user, rather than a general claim that cleanup or setup is done.

- When the user says they cannot see you working or no approval appeared, believe them and recheck reachability and the pending approval before sending anything else.

- Report progress as counts and named blockers while the session runs, so the user never has to ask whether work stopped or the computer is sitting idle.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Do the research, drafting and checking on your own computer first, and reserve the paired computer for the steps that truly need its sign-ins, files or apps.

- Plan long sessions around the approvals they will need, and tell the user up front which steps will ask, so an unanswered card never looks like a stall.
