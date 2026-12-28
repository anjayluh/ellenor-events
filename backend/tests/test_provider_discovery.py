from app.models import User, VendorProfile
from app.models.vendor_catalog import VendorService


def test_provider_priority_aliases_and_filters(client, db_session):
    for name, category, priority, aliases, keywords in [
        ("Alpha Events", "Wedding Planning", 0, [], []),
        ("Ellenor Events", "Wedding Planning", 100, ["Event Planning"], ["Wedding organiser in Uganda"]),
        ("Garden Decor", "Decor", 0, [], []),
    ]:
        user = User(name=name, account_type="SERVICE_PROVIDER")
        db_session.add(user)
        db_session.flush()
        db_session.add(VendorProfile(user_id=user.id, business_name=name, category=category,
                                    listing_priority=priority, category_aliases=aliases, search_keywords=keywords))
    db_session.commit()
    listing = lambda **params: [item["business_name"] for item in client.get("/vendors/marketplace", params=params).json()]
    assert listing(limit=1) == ["Ellenor Events"]
    assert listing(category="Wedding Planning") == ["Ellenor Events", "Alpha Events"]
    assert listing(category="Event Planning") == ["Ellenor Events"]
    assert listing(q="Wedding organiser in Uganda") == ["Ellenor Events"]
    assert listing(category="Decor") == ["Garden Decor"]
