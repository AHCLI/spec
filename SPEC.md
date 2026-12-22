# AHCLI Specification

Version 0.1, draft. The words MUST, MUST NOT, SHOULD and MAY are used as in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

AHCLI (Agent & Human CLI) is for command-line tools used by both people and AI agents. Both are first-class users. The rules make sure they get the same abilities and the same information, and each one comes with a way to check it.

## Terms

- **Reader**: the person or agent running a command.
- **Text view**: what a command prints by default, on stdout and stderr together.
- **JSON view**: what it prints with `--json`.
- **Decision fact**: information a reader needs to choose the next step. That covers which thing this is, its state, how many there are, what was left out, what went wrong, what changed, and what to run next.
- **Target**: the thing a command changes, and the server or account it lives on.

## Rules

### 1. One command for both

- People and agents MUST use the same commands and flags for the same job.
- Anything an interactive screen can do MUST also be possible with arguments and flags.
- `--help` MUST list every command, and `COMMAND --help` its flags. `--help --json` MUST give all commands, flags, effects (rule 5) and exit codes in one document. AHCLI does not fix its shape.

*Check:* finish each interactive job again without a terminal. Compare `--help` with `--help --json`.

### 2. The same facts in both views

- Every command MUST accept `--json`, except one that only opens an interactive screen.
- Every decision fact in one view MUST be in the other. Text may round a value or lay it out differently. JSON may add detail that is not a decision fact.
- When output is cut short, both views MUST say how much is shown, the total if known, and how to get the rest.

*Check:* run the command in both views and compare the facts.

### 3. The format changes only when asked

- Text MUST be the default everywhere. Only a flag may change the format. A pipe, a CI variable or a detected agent MUST NOT.
- Without a terminal, the text MUST stay the same, minus color, animation and cursor movement. `NO_COLOR` and `TERM=dumb` MUST be respected.
- Results go to stdout. Progress, prompts, warnings, errors and interactive screens go to stderr.
- With `--json`, stdout MUST hold one JSON document, or one per line for a stream. When a command fails, the last line of stderr is the JSON error (rule 6), and stdout is empty except for lines a stream had already written.

*Check:* take a command that has all its input. Run it in a terminal, in a pipe, and in a terminal with `AI_AGENT` set. Apart from progress, the text and exit code are the same.

### 4. Ask only when someone can answer

- A command MAY prompt only when stdin and stderr are both terminals and none of these apply: `--json`, `--no-input`, a CI environment, a detected agent.
- A tool that prompts MUST accept `--no-input`.
- When it cannot prompt, a command with missing input MUST exit at once with code 2 and name the argument or flag that supplies it.
- Detecting agents is optional. Besides turning prompts off, it MAY make progress output plainer. It MUST NOT change the format, the facts, or what is allowed. A terminal does not prove that a person is there.
- Tools that detect agents SHOULD read `AI_AGENT` first.

*Check:* leave out each required input, with no terminal attached. The command exits with 2 and does not hang.

### 5. Consent names the target

- Every command MUST declare its effect: `read`, `write`, or `destructive` when it deletes or overwrites something that cannot be restored. Starting or stopping a build is `write`. Deleting a job is `destructive`.
- A `read` command MUST NOT change anything the reader would care about.
- `write` and `destructive` commands MUST accept `--dry-run`, which shows the target and the change and sends nothing that would make it. A dry run needs no consent.
- A `destructive` command MUST require `--confirm` with the full name of what it changes, as in `ci delete team/web --confirm team/web`. A general `--yes` is not enough. At a prompt, a person types the same name.
- The prompt, the dry run and the refusal MUST also show the server or account. The target MUST NOT be guessed, and the environment or a config file MUST NOT supply consent.
- Without consent, the command MUST exit with a non-zero code and say that nothing was changed.
- These rules are the same for every reader.

This prevents mistakes. It is not a security boundary, because an agent can type the name too. Put real limits in the credentials the tool is given.

*Check:* run each `destructive` command with no consent, with `--yes`, and with the wrong name. Nothing changes and the exit code is not 0.

### 6. Errors say what happened and what to do

- Every error MUST give a stable `kind`, a `message`, and `changed`, which says whether this command changed anything: `no`, `yes` or `unknown`. It SHOULD give a `hint` and the `next` commands to run.
- The JSON error is one line. This one is from `ci run web --wait --timeout 90s --json`:

  ```json
  {"error": {"kind": "timeout", "message": "Still waiting after 90s. web #42 may still be running.", "changed": "yes", "next": ["ci wait web 42"]}}
  ```

- Exit codes: `0` the command did its job, `1` it failed, `2` wrong usage or missing input and nothing was attempted, `130` interrupted. A tool MAY add others and MUST list them in `--help`.
- An empty result is `0`, and so is showing a build that failed. Waiting for a build that then fails is `1`, and so is a check that finds problems.

*Check:* cause each kind of error. Compare `changed` with what really happened.

### 7. Long work can be picked up again

- A command that starts work elsewhere MUST print its ID before waiting for it. With `--json`, the ID goes to stderr first and is repeated in the final result or error.
- Waiting MUST stop after a default time limit, which the reader can change. Reaching it exits with `1` and the kind `timeout`.
- When waiting stops early, the command MUST say that the work may continue and give the command that resumes waiting.

*Check:* interrupt a wait with Ctrl+C and with a short time limit. Run the command it suggests.

### 8. Text from elsewhere is data

- Terminal control sequences in logs, names and messages from other systems MUST be removed from the text view. JSON may keep them, escaped.
- Values from other systems MUST be quoted in suggested commands, so they cannot add commands of their own.
- Secrets MUST NOT appear in errors or suggested commands, or in output unless the command exists to return that secret. A tool MUST offer a way to pass a secret other than an argument.

*Check:* print a log that contains `ESC[31m`, and suggest a command for an item named `a'; b`.

## Checking a tool

[`check/parity.py`](check/parity.py) runs one command four ways: in a pipe, in a terminal, in a terminal as an agent, and with `--json`.

```bash
python3 check/parity.py -- mytool list --limit 5
python3 check/parity.py --ignore durationMs -- mytool show 42
```

The command must be safe to repeat, have all its input, finish within 20 seconds and show no live progress. Do not use it on `--help`, which rule 1 covers.

It prints `FAIL` when:

- the exit codes or the text of the runs differ
- piped output contains terminal escape codes
- a JSON text value is missing from the text view
- the JSON is invalid, or an error lacks `kind`, `message` or `changed`

It prints `look` for what a person must judge, such as a number or line found in only one view, or output that moves the cursor. `--ignore` skips a JSON value that is not a decision fact, or that you checked is only rounded or written differently.

A `PASS` covers rule 2, rule 3 and part of rule 6, for that one command. The script does not test CI variables, `NO_COLOR`, `TERM=dumb`, which stream is used, the order of lines, JSON key names, notices about shortened output, or what an exit code means. Use the checks above for those and for the other rules.

## Claiming support

A tool may say "follows AHCLI 0.1" when every command passes the *Check* of every rule, and `parity.py`. Its README names the tool version that was checked, and lists any exceptions and `--ignore` paths.

## Credits

The error fields `kind`, `message` and `hint`, and their place on the last line of stderr, are adapted from [The CLI Spec](https://clispec.dev), Copyright 2026 Ruben Jongejan, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The `changed` and `next` fields were added.
