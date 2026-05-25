# Mode Selection Guide

Decision tree for picking the right mode when the user's intent is ambiguous.

```
Did the user provide an existing .tex file?
|
+-- NO  -> Did they provide data (xlsx/csv)?
|         +-- YES -> Convert mode
|         +-- NO  -> Ask for inputs (cannot proceed)
|
+-- YES -> Did they also provide new data (xlsx/csv)?
          +-- YES -> Is the request "check whether they match" / "is it consistent"?
          |         +-- YES -> Compare mode (read-only, no audit needed)
          |         +-- NO  -> Update mode
          +-- NO  -> Did they ask for a transform (pvalue->stars, decimals, etc.)?
                    +-- YES -> Transform mode
                    +-- NO  -> Did they ask for a style change?
                              +-- YES -> Restyle mode
                              +-- NO  -> Ask which mode they want
```

## Tie-breakers

- "Update this table with new numbers from sheet2.xlsx" -> **Update**.
- "Make this table follow JF style" -> **Restyle**.
- "Convert these p-values into stars" -> **Transform**.
- "Build me a regression table from this csv" -> **Convert**.
- "Does this table match the numbers in results.xlsx?" / "Check whether this .tex matches the data" / "Verify the values" -> **Compare**.

## When unsure, ask

If the user message contains words from multiple buckets (e.g., "convert this table to JF
style and use the new data from y.xlsx"), the request actually means Update + Restyle.
Run Update first, then Restyle — never bundle them in a single pass, because mixing value
changes with style changes makes audit reconciliation harder.
