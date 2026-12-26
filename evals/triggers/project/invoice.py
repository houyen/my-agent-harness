from pricing import format_price, parse_price


def invoice_line(name, price):
    return f"{name}: {format_price(parse_price(price))}"
