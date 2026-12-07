# phdd

A data dictionary and evaluation protocol helper for public health program data.

Before a prevention program can ask "who are we missing?", it needs a written statement of what is being measured, how, and from which source. Partners often count attendance, completion and referral differently, and that document is usually what is missing. `phdd` makes it quick to write one and to check the data against it.

Python 3.9 or later. No other dependencies.

## What it does

| Command | Result |
|---|---|
| `phdd init data.csv` | Drafts a dictionary from a CSV file, guessing each column's type |
| `phdd validate dict.json data.csv` | Checks the data against the dictionary and lists every problem with its line number |
| `phdd protocol dict.json` | Writes an evaluation protocol skeleton in Markdown, with the dictionary as a table |

`validate` reports missing and undocumented columns, values of the wrong type, values outside the allowed list or range, duplicate identifiers, and the share of missing values in each variable. It exits with status 1 when problems are found, so it can run in a scheduled job.

## Install

```
pip install .
```

or run the single file directly: `python phdd.py ...`

## Example

The `examples` folder holds synthetic visit records (no real person is represented) and a completed dictionary.

```
phdd validate examples/visits.dictionary.json examples/visits.csv
```

```
Rows checked: 2400
Result: PASS

variable                type        missing      %  invalid  dupes
client_id               id                0    0.0        0      0
visit_date              date              0    0.0        0      0
...
has_ride                category        147    6.1        0      0
```

```
phdd protocol examples/visits.dictionary.json -o protocol.md
```

See `examples/protocol.md` for the output.

## Dictionary format

A JSON file with a few header fields (`title`, `question`, `population`, `outcome`, `intended_use`, `authorization`, `limitations`) and a list of variables:

```json
{"name": "has_ride", "label": "Has transportation to the clinic", "type": "category",
 "allowed": ["yes", "no"], "required": false, "source": "intake form", "sensitive": false}
```

Types: `integer`, `number`, `category`, `date` (YYYY-MM-DD), `text`, `id`. Numeric and date variables may have `min` and `max`. `missing_codes` overrides the default list of values treated as missing.

## Limits

- `init` produces a draft. Labels, sources and the sensitive flag must be filled in by someone who knows the data.
- The tool checks form, not truth: a valid value can still be wrong.
- It has been tested on synthetic data only.

## Tests

```
python -m unittest -v
```

## License

MIT. See `LICENSE`.
