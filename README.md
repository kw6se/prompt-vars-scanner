# prompt-vars-scanner

`pvars` scans Markdown prompt files for template variables. It reads a simple
frontmatter `vars:` list, finds `[[placeholder]]` references in the body, and
reports variables that were declared but never used or used without a declaration.

## Quick start

Run from a checkout:

python pvars.py examples/ssh-audit.md --strict

Sample prompt:

```markdown
---
vars: host, user, port, distro
---
Review SSH access for [[host]] as [[user]] on port [[port]].
```

Output:

```text
examples/ssh-audit.md
  declared: distro, host, port, user
  used:     host, port, user
  unused:   distro
scanned 1 file(s); 1 with findings
strict mode: findings present
```

## Options

| Flag | Meaning |
| --- | --- |
| `paths...` | One or more Markdown files or directories. Directories are searched recursively. |
| `--strict` | Exit with status 1 when any file has unused or undeclared variables. |
| `--json` | Print an array of per-file records instead of the text report. |
| `--quiet` | Hide clean files and the summary line. |

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Scan completed without strict-mode findings. |
| `1` | Findings were present and `--strict` was set. |
| `2` | A path could not be read or no prompt files matched. |

## Behaviour notes

A declaration block is optional. Files without frontmatter are scanned for
placeholders, but undeclared references are only reported when a `vars:` list is
present. This keeps ad-hoc prompts readable while still catching drift in
prompt libraries.

Supported declaration forms:

- `vars: host, user, port`
- `vars: [host, user, port]`
- `vars: 'host', "user"`

## Tests

python -m unittest discover -s tests -v
