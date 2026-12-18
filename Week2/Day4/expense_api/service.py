from decimal import Decimal


def determine_approval(expense):
    if not expense["employee"] or not expense["employee"].strip():
        return "INVALID"
    if expense["amount"] > 50000:
        return "FINANCE_REVIEW"
    if expense["amount"] >= 10000:
        return "MANAGER_REVIEW"
    if expense["category"] == "EQUIPMENT" and expense["amount"] >= 5000:
        return "MANAGER_REVIEW"
    return "AUTO_APPROVE"


def with_approval(expense):
    return {**expense, "approval": determine_approval(expense)}


def summarize(expenses):
    approvals = {
        "AUTO_APPROVE": 0,
        "MANAGER_REVIEW": 0,
        "FINANCE_REVIEW": 0,
        "INVALID": 0,
    }
    categories = {}
    total = Decimal("0")
    for expense in expenses:
        amount = Decimal(str(expense["amount"]))
        total += amount
        approvals[determine_approval(expense)] += 1
        category = expense["category"]
        categories[category] = categories.get(category, Decimal("0")) + amount
    return {
        "total_claims": len(expenses),
        "total_amount": float(round(total, 2)),
        "by_approval": approvals,
        "by_category": {category: float(round(amount, 2)) for category, amount in categories.items()},
    }
