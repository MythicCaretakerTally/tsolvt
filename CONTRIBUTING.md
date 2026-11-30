# Contributing

Contributions are welcome through focused pull requests.

1. Create a branch from `main`.
2. Keep quantitative changes isolated and document units, sign conventions,
   missing-data behavior, and source assumptions.
3. Add or update deterministic local tests for behavioral changes.
4. Run `pytest`, `ruff check .`, `mypy .`, and the HTML validation command.
5. Do not include credentials, live snapshots, cache files, personal paths, or
   large market-data dumps.

For changes to modeled exposure, explain whether the result is a raw Greek,
position-scaled exposure, or monetized exposure and preserve the existing
research disclaimer.


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
