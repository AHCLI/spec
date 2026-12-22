# Contributing

The most useful contribution is a real tool where a rule fails or a check gives the wrong answer.

## Report a problem

Open an issue with the command you ran, what it printed, and which rule or check is wrong. Remove tokens, host names and other private data first.

## Propose a rule change

Open an issue before a pull request. Say:

1. What goes wrong for a person or an agent today, with a link or a reproducible example.
2. The new wording.
3. How to check it.

A rule must apply to both readers and must be checkable. The specification should stay short, so a new rule needs a stronger case than a clearer one.

Change the wording in `SPEC.md`, the reason in `RATIONALE.md`, and the summary in both READMEs together.

## Change the script

`check/parity.py` uses only the Python standard library. Before you open a pull request, run it against one command that should pass and one that should fail, and include both outputs.

## Versions

Until 1.0, a minor version such as 0.2 may break rules, and the release notes say which. Tools state the version they follow.
