from src.property_watch import CatalogItem, Quote, should_notify


def test_lower_competitor_quote_creates_a_notification_decision():
    item = CatalogItem("building-17", "Riverside maintenance plan", 1800.0, "https://example.com/riverside")
    assert should_notify(item, Quote("building-17", 1650.0, "https://example.com/riverside")) is True
    assert should_notify(item, Quote("building-17", 1800.0, "https://example.com/riverside")) is False
    assert should_notify(item, Quote("building-18", 1200.0, "https://example.com/other")) is False
