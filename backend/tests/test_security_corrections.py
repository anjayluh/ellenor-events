from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
LIFECYCLE_MIGRATION = REPOSITORY_ROOT / "supabase/migrations/202611020001_account_lifecycle_and_provider_roles.sql"
CORRECTION_MIGRATION = REPOSITORY_ROOT / "supabase/migrations/202611030001_security_corrections.sql"


def test_corrections_remove_email_based_admin_promotion_and_unsafe_backfill():
    lifecycle = LIFECYCLE_MIGRATION.read_text()
    corrections = CORRECTION_MIGRATION.read_text()

    assert "update public.users" not in lifecycle.lower()
    assert "drop trigger if exists grant_configured_super_admin_on_user" in corrections
    assert "grant_configured_super_admin" in corrections
    assert "lower(coalesce(new.email" not in corrections.lower()


def test_corrections_enforce_active_lifecycle_and_safe_provider_projection():
    corrections = CORRECTION_MIGRATION.read_text()

    assert "status = 'ACTIVE'" in corrections
    assert "deleted_at is null" in corrections
    assert "create or replace view public.vendor_profiles_public" in corrections
    public_view = corrections.split("create or replace view public.vendor_profiles_public", 1)[1].split("revoke all on public.vendor_profiles_public", 1)[0]
    assert "payment_details" not in public_view
    assert "revoke all on public.vendor_profiles from anon, authenticated" in corrections


def test_corrections_protect_super_admin_and_provider_status_paths():
    corrections = CORRECTION_MIGRATION.read_text()

    assert "role <> 'SUPER_ADMIN' or public.is_super_admin()" in corrections
    assert "public.can_update_own_vendor_profile(user_id, status)" in corrections
    assert "admin.vendors.manage" in corrections
