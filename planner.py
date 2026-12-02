"""Generate a reviewable replenishment draft for one SKU and warehouse."""

import argparse
import hashlib
import json
from pathlib import Path


def integer(record, field, minimum=0):
    value = record[field]
    if type(value) is not int or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")
    return value


def identifier(record):
    value = record["id"]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("id must be a nonempty string")
    return value


def evaluate_option(source, kind, needed, deadline):
    source_id = identifier(source)
    lead = integer(source, "lead_days")
    unit_cost = integer(source, "unit_cost_cents")
    fixed_cost = integer(source, "fixed_cost_cents")
    if kind == "transfer_order":
        capacity = max(0, integer(source, "on_hand") - integer(source, "safety_stock"))
        quantity = needed
    else:
        capacity = integer(source, "capacity")
        quantity = max(needed, integer(source, "minimum_order", minimum=1))

    reasons = []
    if lead > deadline:
        reasons.append("misses_deadline")
    if quantity > capacity:
        reasons.append("insufficient_capacity")
    return {
        "kind": kind,
        "source": source_id,
        "quantity": quantity,
        "lead_days": lead,
        "cost_cents": fixed_cost + quantity * unit_cost,
        "rejections": reasons,
    }


def plan(scenario):
    sku = identifier(scenario["sku"])
    warehouse = scenario["destination"]
    destination = identifier(warehouse)
    deadline = integer(scenario, "due_in_days")
    required = integer(warehouse, "forecast_demand") + integer(warehouse, "safety_stock")
    available = integer(warehouse, "on_hand") + integer(warehouse, "inbound_by_due")
    needed = max(0, required - available)
    result = {
        "sku": sku,
        "destination": destination,
        "shortfall": needed,
        "decision": "no_action",
        "draft": None,
        "options": [],
    }
    if needed == 0:
        return result

    for kind, sources in (
        ("transfer_order", scenario["transfer_sources"]),
        ("purchase_order", scenario["suppliers"]),
    ):
        seen = set()
        for source in sources:
            option = evaluate_option(source, kind, needed, deadline)
            if option["source"] in seen:
                raise ValueError(f"Duplicate {kind} source: {option['source']}")
            if kind == "transfer_order" and option["source"] == destination:
                raise ValueError("Transfer source and destination must differ")
            seen.add(option["source"])
            result["options"].append(option)

    result["options"].sort(
        key=lambda item: (item["cost_cents"], item["lead_days"], item["kind"], item["source"])
    )
    selected = next((option for option in result["options"] if not option["rejections"]), None)
    if selected is None:
        result["decision"] = "manual_review"
        return result

    draft = {
        **{key: value for key, value in selected.items() if key != "rejections"},
        "sku": sku,
        "destination": destination,
        "plan_request_id": identifier(scenario),
        "status": "pending_review",
    }
    canonical = json.dumps(draft, sort_keys=True, separators=(",", ":")).encode("utf-8")
    draft["draft_id"] = hashlib.sha256(canonical).hexdigest()
    result["decision"] = "draft_order"
    result["draft"] = draft
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    args = parser.parse_args()
    try:
        scenario = json.loads(args.scenario.read_text(encoding="utf-8"))
        result = plan(scenario)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Invalid scenario: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
