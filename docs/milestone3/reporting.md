# Reporting API

These platform-wide reports require an authenticated admin account.

| Method | Endpoint | Calculation |
|---|---|---|
| GET | /reports/revenue | Delivered-order totals grouped by restaurant ID |
| GET | /reports/top-items | Item quantities across non-cancelled orders |
| GET | /reports/order-counts | Order counts by status, including cancelled |

## Calculation rules

- Reports read persisted order snapshots without modifying data.
- Monetary values use integer cents.
- Revenue includes delivered orders only.
- Item popularity counts quantities across all non-cancelled orders (popularity rule)
- Items are grouped by stable item ID. Names come from the first qualifying snapshot encountered in stored order history.
- Popularity sorts by descending quantity, then item ID for ties.
- Revenue sorts by restaurant ID; status counts sort by status name.
- Status counts include only statuses present in the dataset.
- Empty datasets return an empty list.
- Reports do not look up current menu prices or names.

## Development tests

From the repository root:

```powershell
python -m pytest tests/test_reports.py -v
python -m pytest -q
```

Tests use temporary commerce data and controlled authentication dependencies.
They cover calculations, cancellations, empty data, ordering, access control,
historical snapshots, and the absence of persistence writes.