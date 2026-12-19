# Ugandan Demo Environment

The repository now includes `backend/scripts/seed_demo_ecosystem.py`, an
idempotent demo-data seeder for an isolated development or preview database.
It creates labelled sample records with Ugandan names, Kampala-area locations,
UGX planning figures and interconnected event relationships.

## Safety

- The script refuses `environment=production`.
- It requires `--confirm SEED_ISOLATED_DEMO_DATA`.
- It never creates passwords, sends emails, sends invitations, or creates
  payment/subscription records.
- Remote Supabase Auth requires a local manifest of already-created Auth user
  IDs. The example is `backend/scripts/demo_auth_manifest.example.json`; copy
  it outside the repository and replace placeholders after creating the
  accounts through the normal UI.
- All seeded records are labelled `[DEMO]` or carry demo metadata.
- The demo emails use `example.test` and the phone numbers are synthetic.

## Refresh

Run only against an isolated development or preview database:

```bash
cd backend
python scripts/seed_demo_ecosystem.py \
  --manifest /private/path/demo_auth_manifest.json \
  --confirm SEED_ISOLATED_DEMO_DATA
```

The stable IDs and upsert behavior make refreshes safe and repeatable. To
reset, discard the isolated preview database or remove only the stable demo
records in that environment; never run the script against production.

## Ecosystem

The seed includes a Nabirye–Kato wedding with an owner, partner, committee,
family and guest-viewer roles; additional introduction, birthday and organiser
events; ten service-provider profiles; vendor records; budget items; tasks;
timeline items; guests and invitation history; a communication; a committee
meeting; and a prepared in-app notification. No external delivery is attempted.
