"""Parse a LaTeX table into a structured cell grid.

The parser is intentionally narrow: it handles the booktabs-style tables this skill
emits, plus the broad family of regression / correlation / summary-stats tables seen in
top economics journals. It does NOT try to be a full LaTeX parser.

Public API:

    parse_table(path)   -> ParsedTable
    ParsedTable.find(row_label, col_label) -> Cell | None
    ParsedTable.numeric_cells() -> Iterable[Cell]

Each Cell records its raw text plus its line/column position in the source file so the
update routine can do byte-level replacement without touching the surrounding LaTeX.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional


LATEX_ESCAPE_PATTERN = re.compile(r"\\([_&%#$])")


def _unescape_latex(s: str) -> str:
    """Convert `gen\\_solar` back to `gen_solar`, etc. Used so labels in the audit JSON
    match the underlying source-data column / row names."""
    return LATEX_ESCAPE_PATTERN.sub(r"\1", s)


RULE_PATTERN = re.compile(r"^\s*\\(top|mid|bottom|cmid)rule.*$")
COMMENT_PATTERN = re.compile(r"(?<!\\)%.*$")
BEGIN_TABULAR_PATTERN = re.compile(r"\\begin\{tabular(?:\*|x)?\}\s*(?:\{[^}]*\})?\s*\{([^}]*)\}")
END_TABULAR_PATTERN = re.compile(r"\\end\{tabular(?:\*|x)?\}")
NUMERIC_TOKEN_PATTERN = re.compile(
    r"""
    ^                                       # start of token
    \s*
    (?P<lparen>[\(\[])?                     # optional opening paren or bracket
    \s*
    (?P<sign>[-+]|\$-\$|\$\\text\{-\}\$)?   # optional sign (math minus too)
    \s*
    (?P<number>\d{1,3}(?:[,\\, ]\d{3})*(?:\.\d+)?|\.\d+|\d+) # number with optional thousands sep
    (?:e(?P<exp>[-+]?\d+))?                 # optional scientific notation
    \s*
    (?P<rparen>[\)\]])?                     # optional closing paren/bracket
    \s*
    (?P<stars>\\sym\{(?P<symstars>\*{1,3})\}|\*{1,3})?  # optional significance stars
    \s*
    $
    """,
    re.VERBOSE,
)


@dataclass
class Cell:
    """One logical cell in the table."""
    row_label: str
    col_label: str
    raw_text: str               # the original token between `&`s
    line_index: int             # zero-based index into ParsedTable.lines
    col_index: int              # which `&`-separated field on that line (0-based)
    is_numeric: bool = False
    parsed: Optional[dict] = None  # populated for numeric cells

    def __repr__(self) -> str:
        return (f"Cell(row={self.row_label!r}, col={self.col_label!r}, "
                f"raw={self.raw_text!r}, line={self.line_index})")


@dataclass
class ParsedTable:
    """A parsed `.tex` table.

    `lines` holds the verbatim source lines so consumers can do byte-level updates.
    `cells` is a list of all data cells; row/col labels are looked up via `find`.
    """
    path: Path
    lines: list[str]
    begin_line: int                 # index of \begin{tabular}
    end_line: int                   # index of \end{tabular}
    col_spec: str
    header_row_indices: list[int]   # indices in `lines` of header rows
    col_labels: list[str]
    rows: list[dict] = field(default_factory=list)  # each: {label, cells: [Cell]}

    def find(self, row_label: str, col_label: str) -> Optional[Cell]:
        for row in self.rows:
            if row["label"] == row_label:
                for cell in row["cells"]:
                    if cell.col_label == col_label:
                        return cell
        return None

    def numeric_cells(self) -> Iterable[Cell]:
        for row in self.rows:
            for cell in row["cells"]:
                if cell.is_numeric:
                    yield cell

    def all_cells(self) -> Iterable[Cell]:
        for row in self.rows:
            for cell in row["cells"]:
                yield cell


def parse_token(token: str) -> Optional[dict]:
    """Try to parse a token as a numeric value with optional parens/brackets/stars.

    Returns a dict with keys {number, sign, lparen, rparen, stars, exp} or None if the
    token isn't numeric.
    """
    if not token.strip():
        return None
    # Strip a trailing line continuation if present
    stripped = token.strip()
    # Normalise LaTeX thousands separators: 8{,}760 -> 8,760, 8\,760 -> 8,760.
    stripped = stripped.replace("{,}", ",").replace("\\,", ",")
    m = NUMERIC_TOKEN_PATTERN.match(stripped)
    if not m:
        return None
    raw_number = m.group("number")
    # Remove LaTeX thousands separators
    clean_number = raw_number.replace(",", "").replace("\\,", "").replace(" ", "")
    try:
        value = float(clean_number)
    except ValueError:
        return None
    sign_token = m.group("sign") or ""
    if sign_token in ("-", "$-$", r"$\text{-}$"):
        value = -value
    exp = m.group("exp")
    if exp:
        value = value * (10 ** int(exp))
    # `stars` group matches either `\sym{***}` or plain `***`; `symstars` captures the
    # `***` part inside `\sym{}` when that form is used. We want a normalised result.
    if m.group("symstars"):
        stars = m.group("symstars")
    elif m.group("stars"):
        stars = m.group("stars")
    else:
        stars = None
    return {
        "value": value,
        "raw_number": raw_number,
        "lparen": m.group("lparen"),
        "rparen": m.group("rparen"),
        "stars": stars,
        "exp": exp,
    }


def _strip_comment(line: str) -> str:
    return COMMENT_PATTERN.sub("", line)


def _is_rule_line(line: str) -> bool:
    return bool(RULE_PATTERN.match(_strip_comment(line)))


def _split_row(line: str) -> list[str]:
    r"""Split a tabular row on `&`, respecting `\&` escapes. Strips the trailing `\\`."""
    line = _strip_comment(line).rstrip()
    # Strip trailing `\\` plus any trailing rule decoration (\hline / \midrule / \cmidrule
    # / \toprule / \bottomrule, with their args). Some authors put a rule on the same
    # line as the row terminator.
    line = re.sub(
        r"\\\\\s*(?:\[[^\]]*\])?\s*\\(?:top|mid|bottom|cmid)rule[^\n]*$",
        "",
        line,
    )
    line = re.sub(r"\\\\\s*(?:\[[^\]]*\])?\s*(?:\\hline)?\s*$", "", line)
    line = line.rstrip()
    # Split on `&` that is NOT preceded by a backslash
    parts: list[str] = []
    buf = ""
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "&":
            buf += "\\&"
            i += 2
            continue
        if ch == "&":
            parts.append(buf)
            buf = ""
            i += 1
            continue
        buf += ch
        i += 1
    parts.append(buf)
    return parts


def parse_table(path: str | Path) -> ParsedTable:
    """Parse the first tabular environment in `path`.

    Raises ValueError if no tabular environment is found or if the structure is too
    irregular to parse confidently.
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=False)

    begin_idx = None
    col_spec = ""
    for i, line in enumerate(lines):
        m = BEGIN_TABULAR_PATTERN.search(line)
        if m:
            begin_idx = i
            col_spec = m.group(1)
            break
    if begin_idx is None:
        raise ValueError(f"No \\begin{{tabular}} found in {path}")

    end_idx = None
    for i in range(begin_idx + 1, len(lines)):
        if END_TABULAR_PATTERN.search(lines[i]):
            end_idx = i
            break
    if end_idx is None:
        raise ValueError(f"No \\end{{tabular}} found after line {begin_idx} in {path}")

    # Walk rows between begin and end, skipping rules and blank lines
    data_line_indices: list[int] = []
    for i in range(begin_idx + 1, end_idx):
        line = lines[i].strip()
        if not line:
            continue
        if _is_rule_line(line):
            continue
        # Only treat as a data line if it contains an unescaped `&` OR a trailing `\\`
        if "&" in line or "\\\\" in line:
            data_line_indices.append(i)

    if not data_line_indices:
        raise ValueError(f"Tabular env at line {begin_idx} contains no data rows")

    # First data line is the header. Try to extract column labels.
    header_idx = data_line_indices[0]
    header_tokens = [t.strip() for t in _split_row(lines[header_idx])]

    # The first column header is usually empty or a placeholder for the row-label column.
    # If it is empty, treat row labels as the implicit first column.
    col_labels: list[str] = []
    for j, tok in enumerate(header_tokens):
        # strip common decorations like \multicolumn{1}{c}{...}
        m = re.match(r"\\multicolumn\{\d+\}\{[^}]*\}\{(.*)\}", tok)
        if m:
            tok = m.group(1).strip()
        # strip \textbf{}, \textit{}, \textsc{}
        tok = re.sub(r"\\text(?:bf|it|sc)\{([^}]*)\}", r"\1", tok)
        tok = tok.strip().strip("$")
        tok = _unescape_latex(tok)
        col_labels.append(tok)

    rows: list[dict] = []
    current_row: Optional[dict] = None
    for idx in data_line_indices[1:]:
        tokens = [t.strip() for t in _split_row(lines[idx])]
        if not tokens:
            continue
        first = tokens[0]
        # A "continuation" row (e.g. SE under a coefficient) has an empty first token
        # but parens in subsequent tokens.
        is_continuation = first == "" and any(
            ("(" in t and ")" in t) or ("[" in t and "]" in t)
            for t in tokens[1:]
        )
        if is_continuation and current_row is not None:
            # Attach as SE row of the previous coefficient row
            row_label = current_row["label"]
            for j, tok in enumerate(tokens):
                if j == 0:
                    continue
                col_label = col_labels[j] if j < len(col_labels) else f"col{j}"
                parsed = parse_token(tok)
                cell = Cell(
                    row_label=row_label,
                    col_label=col_label + "__se",   # SE companion column
                    raw_text=tok,
                    line_index=idx,
                    col_index=j,
                    is_numeric=parsed is not None,
                    parsed=parsed,
                )
                current_row["cells"].append(cell)
            continue

        # Regular data row
        row_label = first
        # Strip LaTeX decorations from the row label
        row_label = re.sub(r"\\text(?:bf|it|sc)\{([^}]*)\}", r"\1", row_label).strip()
        row_label = row_label.strip("$")
        row_label = _unescape_latex(row_label)
        row_cells: list[Cell] = []
        for j, tok in enumerate(tokens):
            if j == 0:
                continue
            col_label = col_labels[j] if j < len(col_labels) else f"col{j}"
            parsed = parse_token(tok)
            cell = Cell(
                row_label=row_label,
                col_label=col_label,
                raw_text=tok,
                line_index=idx,
                col_index=j,
                is_numeric=parsed is not None,
                parsed=parsed,
            )
            row_cells.append(cell)
        current_row = {"label": row_label, "cells": row_cells}
        rows.append(current_row)

    return ParsedTable(
        path=p,
        lines=lines,
        begin_line=begin_idx,
        end_line=end_idx,
        col_spec=col_spec,
        header_row_indices=[header_idx],
        col_labels=col_labels,
        rows=rows,
    )


def main() -> int:
    import argparse
    import json

    ap = argparse.ArgumentParser()
    ap.add_argument("tex_file")
    args = ap.parse_args()
    table = parse_table(args.tex_file)
    out = {
        "col_labels": table.col_labels,
        "rows": [
            {
                "label": r["label"],
                "cells": [
                    {
                        "row_label": c.row_label,
                        "col_label": c.col_label,
                        "raw_text": c.raw_text,
                        "line_index": c.line_index,
                        "col_index": c.col_index,
                        "is_numeric": c.is_numeric,
                        "parsed": c.parsed,
                    }
                    for c in r["cells"]
                ],
            }
            for r in table.rows
        ],
    }
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
