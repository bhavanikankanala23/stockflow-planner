import argparse
import json
import logging
from pathlib import Path

from openai import OpenAIError

from planner import plan
from quote_extractor import SupplierQuote, extract_quote

logger = logging.getLogger(__name__)

QUOTE_FIELDS = (
    "unit_cost_cents",
    "minimum_order",
    "lead_days",
    "capacity",
    "fixed_cost_cents",
)


def plan_from_quote(scenario, quote: SupplierQuote, email_text, supplier_id):
    terms = {field: getattr(quote, field) for field in QUOTE_FIELDS}
    issues = []

    for field, value in terms.items():
        minimum = 1 if field in {"minimum_order", "capacity"} else 0
        if value is None:
            issues.append(f"Missing or ambiguous term: {field}")
        elif value < minimum:
            issues.append(f"{field} must be at least {minimum}")

    if not quote.evidence or any(
        not excerpt.strip() or excerpt not in email_text
        for excerpt in quote.evidence
    ):
        issues.append("Quote evidence needs review.")

    if issues:
        logger.info("quote_validation=failed issues=%s", len(issues))
        return {"decision": "manual_review", "draft": None, "issues": issues}

    logger.info("quote_validation=passed")
    supplier = {"id": supplier_id, **terms}
    updated_scenario = {
        **scenario,
        "suppliers": [
            entry for entry in scenario["suppliers"]
            if entry["id"] != supplier_id
        ] + [supplier],
    }
    return plan(updated_scenario)


def main():
    parser = argparse.ArgumentParser(description="Plan from a supplier email.")
    parser.add_argument("scenario", type=Path)
    parser.add_argument("email", type=Path)
    parser.add_argument("--supplier-id", required=True)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    try:
        scenario = json.loads(args.scenario.read_text(encoding="utf-8"))
        email_text = args.email.read_text(encoding="utf-8")
        quote = extract_quote(email_text)
        result = plan_from_quote(scenario, quote, email_text, args.supplier_id)
    except (OSError, ValueError, KeyError, TypeError, OpenAIError) as error:
        logger.error("workflow_error=%s api_code=%s", type(error).__name__, getattr(error, "code", None),)
        result = {
            "decision": "manual_review",
            "draft": None,
            "issues": [f"Workflow could not complete: {type(error).__name__}"],
        }

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()