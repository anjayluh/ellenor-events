"""Replace only unchanged, seeded demo imagery with bundled Uganda artwork."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import VendorMedia, VendorPackage, VendorPortfolioItem, VendorService
from seed_demo_ecosystem import PROVIDER_CATALOG, PROVIDER_IMAGES, stable_id

OLD_IMAGES = {
    "makeup": "photo-1487412720507-e7ab37603c6f",
    "hair": "photo-1522337360788-8b13dee7a37e",
    "decor": "photo-1519225421980-715cb0215aed",
    "hire": "photo-1507504031003-b417219a0fde",
    "venue": "photo-1464366400600-7168b8af9bc3",
    "catering": "photo-1555244162-803834f70033",
    "photo": "photo-1511285560929-80b456fea0bc",
    "cake": "photo-1578985545062-69928b1d9587",
    "sound": "photo-1501612780327-45045538702b",
    "florist": "photo-1523438885200-e635ba2c371e",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm", choices=["UPDATE_SEEDED_DEMO_IMAGES"])
    args = parser.parse_args()
    with SessionLocal() as db:
        changed = 0
        for key, old_image in OLD_IMAGES.items():
            old_url = f"https://images.unsplash.com/{old_image}?auto=format&fit=crop&w=1400&q=85"
            catalogue = PROVIDER_CATALOG[key]
            records = [
                (VendorMedia, f"media:{key}:cover", "media_url"),
                (VendorMedia, f"media:{key}:profile", "media_url"),
                (VendorPortfolioItem, f"portfolio:{key}", "image_url"),
            ]
            records.extend(
                (VendorService, f"service:{key}:{index}", "image_url")
                for index in range(len(catalogue["services"]))
            )
            records.extend(
                (VendorPackage, f"package:{key}:{index}", "image_url")
                for index in range(len(catalogue["packages"]))
            )
            for model, identity, field in records:
                record = db.scalar(select(model).where(model.id == stable_id(identity)))
                if record is not None and getattr(record, field) == old_url:
                    changed += 1
                    if args.confirm:
                        setattr(record, field, PROVIDER_IMAGES[key])
        if args.confirm:
            db.commit()
        print(f"{'Updated' if args.confirm else 'Would update'} {changed} seeded image references.")


if __name__ == "__main__":
    main()
