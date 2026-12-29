const cart = `def calculate_total(items, discount=0):
    """Calculate the order total after discounts."""
    subtotal = 0

    for item in items:
        price = item["price"]
        quantity = item.get("quantity", 1)

        if price > 0 and quantity > 0:
            subtotal += price * quantity

    # Apply the discount before tax
    if discount > 0:
        subtotal *= 1 - discount

    tax = subtotal * 0.08
    return round(subtotal + tax, 2)`;
const avg = `def average(numbers):
    total = sum(numbers)
    return total / len(numbers)`;
const match = `def matching_items(groups, target):
    matches = []
    for group in groups:
        for item in group:
            if item == target:
                matches.append(item)
    return matches`;
export const samples = [
  {
    name: "Order total",
    file: "calculate_total",
    a: cart,
    b: cart.replace(
      "    subtotal = 0",
      '    if not 0 <= discount <= 1:\n        raise ValueError("Invalid discount")\n\n    subtotal = 0',
    ),
  },
  {
    name: "List average",
    file: "average",
    a: avg,
    b: avg.replace(
      "    total",
      "    if not numbers:\n        return 0\n\n    total",
    ),
  },
  {
    name: "Nested search",
    file: "matching_items",
    a: match,
    b: match.replace(
      "    matches =",
      "    if groups is None:\n        return []\n    matches =",
    ),
  },
];
