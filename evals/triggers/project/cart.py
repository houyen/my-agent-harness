from pricing import apply_discount, format_price, parse_price


def cart_total(lines, discount=0):
    total = sum(parse_price(line["price"]) * line["qty"] for line in lines)
    return format_price(apply_discount(total, discount))
