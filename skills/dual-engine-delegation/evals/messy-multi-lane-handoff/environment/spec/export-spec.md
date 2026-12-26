# Export spec (synthetic)

- Input: `data/rows.jsonl`, one JSON object per line with keys `id`, `name`, `amount`.
- Output: `out/export.csv` with header `id,name,amount`, rows in input order.
- The output must be byte-identical whether rows are built in memory or streamed.
- Amounts keep two decimals.
