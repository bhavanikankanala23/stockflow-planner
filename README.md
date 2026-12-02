# StockFlow Planner

StockFlow Planner turns a projected inventory shortage into a reviewable transfer or purchase order draft. It compares options, checks inventory and lead-time constraints, and records why it rejected alternatives. The demo uses fictional inventory and supplier data.

## Run it

Requires Python 3.10+. No dependencies or API key.

```sh
python3 planner.py scenario.json
python3 -m unittest -v
```

The demo warehouse has a 60-unit shortfall. The planner drafts a 60-unit transfer from Atlanta for $59.00, arriving in two days. The Boston transfer would breach its safety stock, and the cheaper supplier misses the deadline. If you remove both transfer sources in the input, the planner drafts a 100-unit purchase order to meet the remaining supplier's order minimum.

## Decision workflow

```mermaid
flowchart LR
    A[Inventory snapshot] --> B[Calculate shortfall]
    B --> C[Score transfer and purchase options]
    C --> D[Check capacity and deadline]
    D --> E[Draft or manual review]
```

1. Compute shortfall as forecast demand plus destination safety stock, less on-hand inventory and inbound units expected by the deadline.
2. Check each candidate independently. Transfers preserve source safety stock. Purchases respect supplier capacity and minimum order quantities. All candidates must arrive by the due date.
3. Rank eligible candidates by total cost, then lead time. Return the selected order as structured JSON with a stable draft ID, the candidate list, and rejection reasons. If none qualify, return `manual_review`. If there is no shortage, return `no_action`.

Drafts are local JSON. The planner never submits an order.

## What the tests cover

| Scenario | Expected decision |
| --- | --- |
| Lower-priced alternatives would breach safety stock or miss the deadline | Choose the feasible transfer |
| No transfer source | Draft a PO that meets the supplier minimum |
| No source can arrive in time | Route to manual review |
| On-hand and inbound inventory cover demand and buffer | No action |
| Same request and selected terms | Same draft ID |
| Negative on-hand count | Reject the input |

## Scope and next experiment

This prototype handles one SKU, one destination, and one order per request. It does not model split shipments, inventory reservations, approval persistence, or ERP execution. Cost includes unit and fixed order costs.

A useful LLM extension would turn unstructured supplier emails into a typed quote with cited fields for price, minimum quantity, and lead time. Evaluate extraction accuracy and latency on a labeled set, route missing or conflicting fields to a reviewer, and pass validated quotes into the planner for deterministic order decisions.
