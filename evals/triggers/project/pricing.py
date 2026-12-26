"""Shared pricing helpers."""


def parse_price(text):
    return float(text.replace(",", "").strip())


def format_price(amount):
    tmp = f"{amount:,.2f}"
    return tmp


def apply_discount(amount, discount):
    return amount - discount
