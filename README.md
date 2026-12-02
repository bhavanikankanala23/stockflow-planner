# StockFlow Planner

StockFlow Planner turns an inventory shortfall into a reviewable purchase or transfer order draft. It uses an LLM to extract structured terms from a fictional supplier email, then uses Python to compare options against inventory, cost, and delivery constraints.

## Demo results

Both scenarios use the same supplier email and a 60-unit shortfall for `COFFEE-12` in New York.

| Scenario | Selected draft | Quantity | Total cost | Lead time |
| --- | --- | ---: | ---: | ---: |
| Purchase only | Purchase from `SUPPLIER-DEMO` | 100 units | $133.00 | 4 days |
| Purchase vs. warehouse transfer | Transfer from `ATL` | 60 units | $59.00 | 2 days |

In the purchase-only scenario, the supplier's 100-unit minimum determines the order quantity. The total is `100 × $1.25 + $8.00` in fixed fees.

In the comparison scenario, the $38.00 Boston transfer lacks available inventory after accounting for safety stock. The $53.00 supplier option misses the deadline. Atlanta is the lowest-cost feasible option.

Both live runs passed quote validation and produced drafts marked `pending_review`. On those two runs, `gpt-4.1-mini` took 2.466 s and 2.412 s and reported 379 total tokens per call. These are observations from the demo.

## Quick start

Use Python 3.10 or later. From the project folder on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run the original planner or the full local test suite without an API key:

```bash
python planner.py scenario.json
python -m unittest -v
```

The planner demo selects the 60-unit Atlanta transfer. The test suite should end with `Ran 10 tests` and `OK`.

## Live supplier email demo

Create a local `.env` file in the project folder. Replace the placeholder with an OpenAI API key that has access to the configured model. The live demo requires available OpenAI API credits.

```dotenv
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4.1-mini
```

Keep `.env` local. The repository's `.gitignore` excludes it.

Run the purchase-only scenario:

```bash
python run_workflow.py scenario_purchase.json supplier_email.txt --supplier-id SUPPLIER-DEMO
```

Then run the same email against the original scenario with warehouse and supplier options:

```bash
python run_workflow.py scenario.json supplier_email.txt --supplier-id SUPPLIER-DEMO
```

Look under `draft` in the JSON output for the selected order. The `options` array shows the candidates and any rejection reasons. Costs are represented in integer cents.

## How it works

```mermaid
flowchart LR
    A[Supplier email] --> B[Structured quote]
    B --> C[Python validation]
    C -->|Valid| D[Compare order options]
    C -->|Invalid| E[Manual review]
    D -->|Feasible option| F[Draft for review]
    D -->|No feasible option| E
```

1. **Extract supplier terms.** The OpenAI Responses API returns a structured quote with unit price, fixed fee, minimum order quantity, capacity, lead time, and supporting email excerpts.
2. **Validate the quote.** Python checks that required values are present, quantities and costs meet basic numeric constraints, and the quoted excerpts appear in the source email.
3. **Calculate the shortfall.** The planner adds forecast demand and destination safety stock, then subtracts on-hand inventory and inbound units expected by the deadline.
4. **Compare options.** Transfers must preserve the source warehouse's safety stock. Purchases must meet supplier minimums and capacity limits. Both must arrive by the deadline. The planner ranks feasible options by total cost, then lead time.
5. **Return a decision.** The workflow returns a structured draft for human review, `manual_review` when it cannot safely draft an order, or `no_action` when inventory covers demand and safety stock. The live workflow logs model latency, token usage, and validation status.

## What the tests cover

The 10 local tests use predefined inputs and make no API calls.

| Area | Checks |
| --- | --- |
| Inventory planning | Source safety stock, supplier minimums, delivery deadlines, sufficient inventory, and invalid inventory |
| Draft consistency | Identical inputs reproduce the same draft ID |
| Quote workflow | A valid quote produces the expected purchase draft. Missing price, an invented excerpt, or late delivery sends the case to manual review. |

## Project files

| File | Purpose |
| --- | --- |
| `planner.py` | Inventory planning logic and standalone CLI |
| `quote_extractor.py` | OpenAI integration and structured supplier quote |
| `run_workflow.py` | Quote validation and end-to-end workflow CLI |
| `scenario.json` | Scenario with purchase and transfer options |
| `scenario_purchase.json` | Purchase-only scenario that receives a supplier quote at runtime |
| `supplier_email.txt` | Fictional supplier quote used in both live demos |
| `test_planner.py` | Six planner tests |
| `test_quote_workflow.py` | Four supplier quote workflow tests |
| `requirements.txt` | Python dependencies for extraction and workflow tests |

## Scope

This prototype plans for one SKU, one destination, and one order per request. It produces local JSON drafts for human review. Split shipments, inventory reservations, and ERP execution are outside the prototype's scope.

The evidence check confirms that excerpts appear in the email. Reviewers should still verify that the excerpts support each extracted value. Both live demos use the same fictional email. A useful next evaluation would measure field-level accuracy on labeled emails with missing terms, conflicting prices, and different date and currency formats.