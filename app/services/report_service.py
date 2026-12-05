from collections import Counter

from app.repositories.commerce_repository import CommerceRepository


class ReportService:
    def __init__(self, repo=None):
        self.repo = repo or CommerceRepository()

    def revenue_by_restaurant(self):
        totals = Counter()

        for order in self.repo.read()["orders"].values():
            if order["status"] == "delivered":
                totals[order["restaurant_id"]] += order["total_cents"]

        return [
            {
                "restaurant_id": restaurant_id,
                "revenue_cents": total,
            }
            for restaurant_id, total in sorted(totals.items())
        ]

    def most_ordered_items(self):
        items = {}

        for order in self.repo.read()["orders"].values():
            if order["status"] == "cancelled":
                continue

            for line in order["items"]:
                item = items.setdefault(
                    line["item_id"],
                    {
                        "item_id": line["item_id"],
                        "name": line["name"],
                        "quantity_ordered": 0,
                    },
                )
                item["quantity_ordered"] += line["quantity"]

        return sorted(
            items.values(),
            key=lambda item: (-item["quantity_ordered"], item["item_id"]),
        )

    def order_counts_by_status(self):
        counts = Counter(
            order["status"]
            for order in self.repo.read()["orders"].values()
        )

        return [
            {"status": status, "count": count}
            for status, count in sorted(counts.items())
        ]