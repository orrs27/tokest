# Heuristic notes

The estimator avoids a real tokenizer on purpose. Reports are meant for
budgeting and diffing, not for billing, so a cheap deterministic blend is
preferable to a model download inside CI.

## Blend

Each heuristic exposes three coefficients:

- `chars_per_token`: the classic character ratio used as a lower bound.
- `tokens_per_word`: weight applied to regex word and punctuation pieces.
- `punctuation_weight`: extra cost per non-alphanumeric piece.

The final value is `0.5 * chars_ratio + 0.5 * word_ratio + punctuation_cost`,
rounded to the nearest integer and floored at one for non-empty input.

## Calibration

| Model | chars/token | tokens/word | punctuation | Intended input |
| --- | --- | --- | --- | --- |
| `heuristic-v1` | 4.0 | 1.3 | 0.25 | mixed prose and code |
| `heuristic-v0` | 4.5 | 1.0 | 0.00 | legacy comparisons |
| `code-tight` | 3.2 | 1.6 | 0.40 | dense source files |

## Known limitations

- Tables, base64 blobs and minified bundles skew the character ratio.
- The blend ignores whitespace runs entirely.
- Empty files always report zero tokens; whitespace-only files do too.
- Totals are only comparable within the same model name.
