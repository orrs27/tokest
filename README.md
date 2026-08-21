# tokest

tokest estimates token counts for a source tree using a pluggable
heuristic. It is a pure standard-library tool: no tokenizer downloads, no
network calls, and the same input always produces the same totals.

## Quick start

```sh
python src/cli.py docs/ --model heuristic-v1
```

Estimate a single file and keep the machine-readable form:

```sh
python src/cli.py src/tokest.py --json > tokens.json
```

## Flags

| Flag | Default | Description |
| --- | --- | --- |
| `paths` | required | Files or directories to scan; directories are walked recursively. |
| `--model NAME` | `heuristic-v1` | Heuristic used for the estimate. Unknown names exit with code 2. |
| `--ext SUFFIX` | built-in list | Restrict scanning to a suffix. Repeat the flag for several. |
| `--json` | off | Print the report as JSON instead of a table. |
| `--sqlite PATH` | off | Append one row per file to a SQLite table named `estimates`. |
| `--list-models` | off | Print known heuristics with their notes and exit. |

## Sample output

```text
$ python src/cli.py docs/ --model heuristic-v1
path                chars    tokens
----------------  --------  --------
docs/heuristics.md     1180       318
total                  1180       318
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Report produced. |
| `2` | Unknown model name or missing path. |

## Heuristics

`heuristic-v1` blends a character ratio with a word ratio and adds a small
penalty for punctuation. `heuristic-v0` keeps the older character-only
behaviour, and `code-tight` is calibrated for dense source files. The blend
and its calibration notes live in `docs/heuristics.md`.

## Tests

```sh
python -m unittest discover -s tests -v
```
