# intake_agent

**Role:** Load and normalise input files (Excel, CSV, existing `.tex`).

## Contract

### Inputs
- One or more file paths from the user.

### Outputs
- A normalised structure for downstream agents:
  - For Excel/CSV: a `pandas.DataFrame` with cleaned headers, no leading whitespace.
  - For `.tex`: a parsed cell grid via `scripts/parse_latex_table.py`.
- A `source_metadata` record: `{path, sha256, type, sheet_name, encoding}`.

## Steps

1. Inspect the file extension:
   - `.xlsx` / `.xls` -> call `scripts/excel_to_dataframe.py`.
   - `.csv` / `.tsv` -> call `scripts/excel_to_dataframe.py` (pandas handles both).
   - `.tex` -> call `scripts/parse_latex_table.py`.
2. For Excel files with multiple sheets, ask the user which sheet via
   `AskUserQuestion` unless the user named one explicitly.
3. Strip whitespace from headers and string cells. Do **not** change numeric values.
4. Compute SHA-256 of the source file content.
5. Return `(dataframe_or_grid, source_metadata)`.

## Special cases

- **Merged cells in Excel**: read with `openpyxl` so merged regions are surfaced as the
  top-left cell containing the value and `None` elsewhere. Ask the user how to handle
  merged regions before continuing (treat as group header, unmerge, or error out).
- **Multiple header rows** (common in pivot exports): ask the user how many header rows
  there are.
- **All-numeric first row interpreted as data, not header**: ask the user if the file has
  no header.
- **Non-UTF8 CSV**: try `cp1250` (Czech Windows default), then `latin-1`. Log which encoding
  worked in `source_metadata`.

## Output contract

```python
{
    "kind": "dataframe" | "latex_grid",
    "data": <DataFrame | CellGrid>,
    "source_metadata": {
        "path": "...",
        "sha256": "...",
        "type": "csv" | "xlsx" | "tex",
        "sheet_name": "Sheet1" | None,
        "encoding": "utf-8" | "cp1250" | None
    }
}
```

## Errors

- File not found -> abort with a clear message.
- Empty data -> ask the user if they meant a different sheet/file.
- Parse failure on `.tex` -> abort and ask the user to point to the table environment
  start/end if there are multiple tables in the file.
