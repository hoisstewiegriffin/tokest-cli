# tokest-cli

Token counts for docs trees, using a small pluggable heuristic. No network, no tokenizer downloads.

## Quick start

python -m tokest docs/ --model heuristic-v1

Show JSON for a single file:

python -m tokest docs/guide.md --json

## Models

| model | behavior |
| --- | --- |
| heuristic-v1 | four characters per token, rounded up |
| word-ratio-v1 | words divided by 0.75, rounded up |

## Flags

| flag | default | notes |
| --- | --- | --- |
| paths | required | files or directories |
| --model | heuristic-v1 | name from the table above |
| --json | off | emit one JSON object |
| --min-tokens | 0 | hide files below this count |
| --exclude | none | repeatable glob for relative paths |

Exit codes: 0 when at least one file is scanned, 1 when nothing matches, 2 for bad arguments or missing paths.

## Sample input

docs/
  intro.md
  api/reference.md
  assets/logo.png

python -m tokest docs/ --model word-ratio-v1 --exclude 'assets/*'

## Sample output

docs/api/reference.md  412
docs/intro.md          96
TOTAL                  508 tokens across 2 files (word-ratio-v1)

Binary files and unreadable text are listed as skipped in JSON mode.

## Development

python -m unittest discover -s tests -v
python -m py_compile tokest/*.py

## Limits

The heuristics are estimates. They do not replace model-specific tokenizers when exact billing matters.
Exclude globs are matched against the full path string, not only the basename.
