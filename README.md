# AHCLI

**Agent & Human CLI. One command, two first-class users.**

English | [简体中文](README.zh-CN.md)

AHCLI is a short specification for command-line tools that people and AI agents both use. It has eight rules, and a script that compares what each of them gets to see.

```console
$ ci wait web 42
error build_failed: web #42 ended as failure after 3m12s.
Nothing was changed.
next: ci log web 42

$ ci wait web 42 --json
{"error":{"kind":"build_failed","message":"web #42 ended as failure after 3m12s.","changed":"no","next":["ci log web 42"]}}
```

The command, facts, exit code and next step are the same. Only the format differs, and only because the caller asked.

## The rules

1. **One command for both.** No agent-only commands, no jobs that need a person at a screen.
2. **The same facts in both views.** Neither text nor JSON leaves out a fact the other has. If a long result is cut short, both say so.
3. **The format changes only when asked.** Not because of a pipe, CI or a detected agent.
4. **Ask only when someone can answer.** Otherwise fail at once and name the missing input.
5. **Consent names the target.** `--yes` cannot delete anything.
6. **Errors say what happened and what to do.** Including whether anything was changed.
7. **Long work can be picked up again.** The ID comes first, then the waiting.
8. **Text from elsewhere is data.** It cannot control the terminal or add commands.

Read the [specification](SPEC.md) for the exact wording and the [rationale](RATIONALE.md) for the evidence behind each rule.

## Check a command

```bash
git clone https://github.com/AHCLI/spec ahcli && cd ahcli
python3 check/parity.py -- mytool list
```

The script runs the command four times, so pick one that is safe to repeat. It finds missing values and changed formats, and lists what a person still has to judge. The specification says [what it does not cover](SPEC.md#checking-a-tool). It needs Python 3.9 or later on macOS or Linux.

## What AHCLI leaves out

Natural-language input, memory, planning loops and sandboxes belong to the agent that calls the tool. AHCLI covers the tool. It does not prescribe a language, framework or terminal UI library.

## Related work

AHCLI is not the first to say that people and agents matter equally. [The CLI Spec](https://clispec.dev) and [Vercel's CLI guidelines](https://vercel.com/design/cli) both do, and AHCLI builds on them. What it adds is a rule that both views carry the same facts, and a check that runs the tool in a real terminal. The [rationale](RATIONALE.md#how-it-compares) lists where the specifications disagree.

## Status

Version 0.1 is a draft and will change. No public tool claims support yet. To report a rule that does not work for your tool, [open an issue](https://github.com/AHCLI/spec/issues). See [CONTRIBUTING.md](CONTRIBUTING.md) before sending a change.

Licensed under [Apache 2.0](LICENSE). The error format is adapted from The CLI Spec; see the [credits](SPEC.md#credits).
