import argparse

from sqlalchemy import func

from app.db.session import SessionLocal
from app.models.user import User
from app.models.vendor_catalog import VendorMedia, VendorService
from app.models.vendor_portal import VendorProfile


EMAIL = "ellenoreventsug@gmail.com"
BIO = (
    "Ellenor Events is a wedding planning and coordination company helping couples bring their "
    "wedding visions to life with elegance, thoughtful organisation and intentional attention to detail.\n\n"
    "Every celebration should reflect the people at its heart. From the first planning conversations "
    "to the wedding day, we help couples bring together the people, decisions and service providers "
    "that make their celebration meaningful.\n\n"
    "Whether you need guidance at the beginning, support throughout the planning process or a team "
    "to coordinate the wedding day, we bring a thoughtful approach and a clear eye for detail.\n\n"
    "Elegant. Timeless. Intentional."
)
KEYWORDS = [
    "Wedding planner", "Wedding planning", "Event planner", "Event planning",
    "Wedding coordinator", "Wedding coordination", "Wedding management", "Full wedding planning",
    "Day coordination", "Wedding consultation", "Wedding organiser",
    "Wedding organiser in Uganda", "Wedding planner in Kampala",
]
SERVICES = [
    ("Full Wedding Planning", "Professional support throughout your planning journey: defining your vision and priorities, organising the budget, timeline and checklist, considering guest needs, identifying and coordinating vendors, and bringing venue and logistical arrangements together."),
    ("Wedding Day Coordination", "For couples who have planned much of their wedding. We review plans and the programme in advance, brief and coordinate service providers, oversee agreed event-day arrangements and help resolve coordination issues during the celebration."),
    ("Wedding Planning Consultation", "A planning conversation to discuss your vision, review progress and priorities, explore budget and planning decisions, identify gaps or challenges and establish practical next steps."),
]
IMAGES = [
    ("cover", "Contemporary Ugandan garden wedding reception"),
    ("planning", "Planner collaborating with a couple on wedding arrangements"),
    ("reception", "Garden reception with sage and ivory table styling"),
    ("ceremony", "Floral ceremony aisle in natural surroundings"),
    ("consultation", "Couple and planner reviewing wedding plans"),
    ("coordination", "Coordinators reviewing event-day preparations"),
    ("details", "Editorial wedding stationery and table details"),
    ("celebration", "Couple and guests celebrating together"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    with SessionLocal() as db:
        user = db.query(User).filter(func.lower(User.email) == EMAIL).one_or_none()
        if not user or user.account_type != "SERVICE_PROVIDER" or user.status != "ACTIVE" or user.deleted_at:
            raise SystemExit("An active service-provider account for the authorised business email is required.")
        profile = db.get(VendorProfile, user.id)
        if profile and profile.business_name.strip().casefold() != "ellenor events":
            raise SystemExit("Refusing to overwrite a different provider profile.")
        if not args.apply:
            print("Dry run: authorised provider found; no changes made. Use --apply to publish.")
            return
        if not profile:
            profile = VendorProfile(user_id=user.id)
            db.add(profile)
        profile.business_name = "Ellenor Events"
        profile.category = "Wedding Planning"
        profile.category_aliases = ["Event Planning"]
        profile.search_keywords = KEYWORDS
        profile.listing_priority = 100
        profile.contact_email = EMAIL
        profile.contact_phone = "+256774622827"
        profile.location = "Kampala, Wakiso, Entebbe · Uganda"
        profile.bio = BIO + "\n\nServing Kampala, Wakiso, Entebbe and surrounding areas, with wider Uganda coverage where arrangements can be made."
        profile.status = "active"
        db.flush()
        for order, (name, description) in enumerate(SERVICES):
            service = db.query(VendorService).filter_by(vendor_user_id=user.id, name=name).one_or_none()
            if service and service.price_unit != "ENQUIRY":
                raise SystemExit("Refusing to replace an existing priced service. Review it manually.")
            if not service:
                service = VendorService(vendor_user_id=user.id, name=name)
                db.add(service)
            service.category = "Wedding Planning"
            service.description = description
            service.price_amount = 0
            service.price_unit = "ENQUIRY"
            service.currency = "UGX"
            service.is_active = True
            service.sort_order = order
        for order, (slug, description) in enumerate(IMAGES):
            url = f"/assets/ellenor-planning/{slug}.webp"
            media = db.query(VendorMedia).filter_by(vendor_user_id=user.id, media_url=url).one_or_none()
            if not media:
                media = VendorMedia(vendor_user_id=user.id, media_url=url)
                db.add(media)
            media.media_kind = "COVER" if order == 0 else "PORTFOLIO"
            media.alt_text = description
            media.caption = "AI-generated editorial illustration; not a documented Ellenor Events wedding."
            media.sort_order = order
            media.is_public = True
        db.commit()
        print("Ellenor Events provider profile, services and editorial gallery published.")


if __name__ == "__main__":
    main()
