# Privacy and local data

LaneOrchestrator is a set of Codex skills and local Python tools. It has no maintainer-operated backend, analytics client or account system. The Python router does not send your code or usage records to the maintainer. Using Codex still involves the Codex service and whatever tools your organisation enables.

## What moves where

| Activity | Data used | Where it goes |
| --- | --- | --- |
| Routing and checking a change | Your goal, selected files, relevant code, settings, tests and errors | The current Codex conversation. Workers can receive the context they need. The host can process prompts, tool results and replies on its servers. |
| Discovery and setup | Names and descriptions of skills and agents, project markers, file metadata, observed profile contents, interpreter and CLI availability | Local inspection. A setup preview can display absolute paths, file contents and local settings in the conversation. |
| Activation and configuration | Explicit selections, file hashes, proposed changes, receipts, previous versions | Your Codex home on this machine. Approval applies only to the reviewed plan. |
| Controlled work | Task and launch identifiers, settings, timestamps, reservations, counters, outcome evidence and optional task-scoped thread fingerprints supplied by the host | A private local ledger when enabled. Use opaque IDs. The ledger does not need the prompt, source tree, credentials or payment details. |
| Optional editor handoff | A host-approved request, source text and hashes tied to a specific workspace and recipient | The Python formatter returns text to the integrating host. That host can send it to its selected provider. The ledger retains a fingerprint of the approval, without the source or request text. |
| Support | Information you choose to send | GitHub and the recipients of your report. Public issues and discussions are visible to everyone. |

The host adapter compares hashed thread and turn evidence to help keep review independent and reconnect to the same turn. It leaves raw thread and turn IDs out of receipts. These fingerprints can link attempts within the task. Treat them as private and use a new opaque task ID for each project assignment. Editor integrations must inspect the exact sources for sensitive information, get approval for the intended disclosure and keep source data out of logs. The plugin never enables this sharing automatically.

The host can use network services for sign-in, models, plugin installation, updates, permitted tools and other operations. An authorised coding task can itself need the network. Your client settings, plan, organisation policies and provider terms govern that processing and retention. See [OpenAI privacy information](https://openai.com/policies/privacy-policy/) and [GitHub privacy information](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement). This plugin cannot delete provider records or measure your account bill.

## Storage and removal

The default home is `~/.codex`. A configured `CODEX_HOME` takes precedence. The plugin cache belongs to the host. Optional global profiles live in its `agents` directory. LaneOrchestrator stores configuration, approvals, installation receipts, local backups, review files and optional usage databases under `laneorchestrator` in the same home. A project brief is created only on explicit request. Your code changes and test outputs follow your project’s own retention practices.

Plans expire for approval after ten minutes. Expiry does not guarantee file deletion. Cancel unused activation previews. Explicit successful `usage finish` removes a task database by default. Pending work and explicitly retained records stay on disk. Configuration, profiles, recovery information, exports and other local files can remain until you remove them. Removing the plugin alone leaves these files intact.

Review [removal and recovery](docs/removal.md) before deleting state. Keep the receipts until you have removed or adopted managed profiles. Back up your own settings and check for work in progress. Your OS backups and Codex conversations have independent retention policies.

## Control what you share

Prefer Essential for work that needs no persistent profiles. Keep secrets out of file excerpts, task identifiers, prompts and reports. Treat terminal output as potentially sensitive. For a privacy question, use [support](SUPPORT.md) with a redacted example. Report suspected exposure privately through [security reporting](SECURITY.md).
