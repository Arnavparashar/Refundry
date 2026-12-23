import pytest

from refundry.core.visitor_limit import visitor_key


@pytest.mark.parametrize(
    ("one", "other", "same"),
    [
        ("203.0.113.7", "203.0.113.7", True),
        ("203.0.113.7", "203.0.113.8", False),
        ("203.0.113.7", "::ffff:203.0.113.7", True),
        ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9", True),
        ("2001:db8:1:2::1", "2001:db8:1:3::1", False),
        ("", "not an address", False),
    ],
)
def test_which_addresses_are_one_visitor(one: str, other: str, same: bool) -> None:
    assert (visitor_key(one) == visitor_key(other)) is same
