# Rationale

Why each rule exists, what it is based on, and where others disagree. Sources were read in December 2026.

## How it compares

| | Default text or JSON | Main audience | Check |
|---|---|---|---|
| [clig.dev](https://clig.dev) | Text, JSON on request | People first | None |
| [Vercel's CLI guidelines](https://vercel.com/design/cli) | Text, JSON on request, with a stated exception for two log commands | Both | Describes a test matrix; no published tool |
| [The CLI Spec](https://clispec.dev) | Text in a terminal, JSON preferred in a pipe | Both | Schema validator and scorer, run through pipes |
| [maelys agent-cli](https://github.com/maelys-dev/agent-cli-spec) | Text, JSON on request | Both | Conformance kit; runs shell completion in a terminal |
| [cli-agent-spec](https://github.com/cli-agent-spec/cli-agent-spec) | JSON required in a pipe | Agents | Conformance kit |
| [AXI](https://github.com/kunchenguid/axi) | A compact format called TOON | Agents | Source review and benchmarks |
| **AHCLI** | Text, JSON on request | Both | Runs commands in a terminal and a pipe, and compares facts |

We found no other reusable check that runs ordinary commands in a real terminal and compares what they say with the JSON. If you know of one, please open an issue.

Rule 1 requires a machine-readable description of every command, but AHCLI does not define another format for it. The CLI Spec's schema and [usage](https://usage.jdx.dev) both work. The CLI Spec's `effects` field says whether a retry is safe, not whether something is lost, so put the AHCLI effect in an extra property such as `x-ahcli-effect`.

## The rules

**1. One command for both.** Separate paths drift apart. In Vercel CLI 50.17.1, `vercel link` run by an agent asked for `--scope` and then [ignored it](https://github.com/vercel/vercel/issues/15068).

**2. The same facts in both views.** People and agents often work on the same problem, one after the other. If one of them cannot see something, they reach different conclusions. Output that is cut short without a notice misleads both: in [AXI's own benchmark](https://github.com/kunchenguid/axi/blob/main/bench-github/published-results/STUDY.md), agents counted a repository's labels correctly in 5 of 5 runs with a tool that returned all 126 and a count, and in 0 of 5 with `gh`, which returned 30 and did not say there were more.

**3. The format changes only when asked.** Output is a contract with the caller. PHP-CS-Fixer switched to JSON when it detected an agent, and a user [reported it as a bug](https://github.com/PHP-CS-Fixer/PHP-CS-Fixer/issues/9655).

Others chose differently. Cloudflare's `cf` [prints JSON by default](https://blog.cloudflare.com/cloudflare-cf-cli-launch) because it expects mostly agents. Hugging Face's `hf` [gives detected agents a different format](https://github.com/huggingface/blog/blob/main/hf-cli-for-agents.md). One author [reports](https://www.hahwul.com/posts/2026/building-ai-friendly-clis/) that agents did better with JSON than with text in their own tasks. AHCLI does not claim that text is better for agents. An agent that wants JSON asks for it, and a person who pipes output to `grep` gets the same lines they just saw.

**4. Ask only when someone can answer.** A terminal is a weak sign of a person. Interactive Gemini CLI [runs commands in one](https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/configuration.md), and Codex can ask for one. Agent detection is weak too, so a wrong guess has to be harmless. The [`AI_AGENT` proposal](https://github.com/agentsmd/agents.md/issues/136) also says it must not be used for authorization or to skip confirmation.

**5. Consent names the target.** Without a terminal, `wrangler d1 delete` [answered its own question with yes](https://github.com/cloudflare/workers-sdk/issues/17098) and deleted the database. Another Wrangler command [answered no and exited with 0](https://github.com/cloudflare/workers-sdk/issues/17158), so a cleanup job looked successful. A generic `--yes` is also easy to add out of habit. In December 2026 Vercel [stopped accepting it from agents](https://vercel.com/docs/cli/release-notes) for deleting cached content. It asks for the project's name instead, and ties the approval to a digest of what will be deleted. AHCLI applies this to people as well, so there is one behavior to learn and test.

**6. Errors say what happened and what to do.** After a failure, the first question is whether it is safe to try again. That is why `changed` is required. Exit codes above 1 have no shared meaning: `2` is [cancelled in gh](https://github.com/cli/cli/blob/trunk/internal/ghcmd/cmd.go), wrong usage in Vercel's guidelines, and [changes present](https://developer.hashicorp.com/terraform/cli/commands/plan) in `terraform plan -detailed-exitcode`. AHCLI fixes four codes and leaves the detail to `kind`. The fields `kind`, `message` and `hint`, and their place on the last line of stderr, are adapted from [The CLI Spec](https://clispec.dev), Copyright 2026 Ruben Jongejan, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). `next` follows Vercel's error documents, simplified to a list of commands. The CLI Spec has a true-or-false `changed` in successful results. AHCLI puts it in errors and adds `unknown`, because a command that failed may not know.

**7. Long work can be picked up again.** Agents do not wait forever. Codex [returns after 10 seconds by default](https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/shell_spec.rs), and Claude Code [has a default limit of two minutes](https://code.claude.com/docs/en/tools-reference.md), after which it usually moves the command to the background and in some setups stops it. People close laptops. In each case the ID must already be on the screen.

**8. Text from elsewhere is data.** A release of the jqwik library [printed an instruction to coding agents](https://github.com/jqwik-team/jqwik/issues/708) and then erased it on terminals, so people did not see it. Suggested commands need the same care: Vercel's CLI once [repeated a token](https://github.com/advisories/GHSA-pgf8-2hgj-grqg) in its suggestions. Removing control sequences does not stop prompt injection. It makes sure that both readers see the same text.

## Open questions

- **Stale consent.** The target can change between `--dry-run` and the real command. Vercel and maelys tie approval to a fingerprint of the preview. Should AHCLI?
- **Facts only in text.** The script fails when a JSON value is missing from the text. In the other direction it can only list lines and numbers for a person to judge. Is there a reliable way to do more?
- **Evidence.** We know of no controlled study that compares text and JSON from the same tool on real agent tasks. Results that contradict rule 3 are welcome.
