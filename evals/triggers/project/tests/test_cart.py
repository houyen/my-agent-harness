from cart import cart_total


def test_cart_total():
    assert cart_total([{"price": "1,000", "qty": 2}], discount=500) == "1,500.00"
