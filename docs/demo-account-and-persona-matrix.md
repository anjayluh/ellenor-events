# Demo Account and Persona Matrix

The seeder uses controlled `example.test` identities. Authentication accounts
must be created through the normal registration/provider onboarding flow in an
isolated environment, then their Auth IDs are placed in the private manifest.
Passwords are never stored in the repository or this document.

| Persona | Demo identity | Event relationship | Expected access |
| --- | --- | --- | --- |
| Nabirye Achen | `demo.bride@example.test` | Wedding owner | Full event planning access |
| Kato Mugisha | `demo.groom@example.test` | Wedding partner | Shared planning access |
| Grace Atim | `demo.chair@example.test` | Committee chair | Planning and committee access |
| Brian Okello | `demo.committee.one@example.test` | Committee member | Assigned planning work |
| Sarah Nakato | `demo.committee.two@example.test` | Committee member | Assigned planning work |
| Auntie Prossy Nambasa | `demo.family@example.test` | Family viewer | Read/contribution-limited access |
| Peter Wekesa | `demo.guest@example.test` | Guest viewer | Read-only event access |
| Doreen Namukasa | `demo.organiser@example.test` | Separate event owner | Own event only |
| Mirembe Bridal Studio | `demo.makeup@example.test` | Service provider | Own provider profile/bookings |
| Najjemba Hair Atelier | `demo.hair@example.test` | Service provider | Own provider profile/bookings |
| Kampala Garden Events | `demo.decor@example.test` | Service provider | Own provider profile/bookings |
| Nile Tent and Chair Hire | `demo.hire@example.test` | Service provider | Own provider profile/bookings |
| The Olive Garden | `demo.venue@example.test` | Service provider | Own provider profile/bookings |
| Luwero Table Catering | `demo.catering@example.test` | Service provider | Own provider profile/bookings |
| Lake Victoria Stories | `demo.photo@example.test` | Service provider | Own provider profile/bookings |
| Kira Cake House | `demo.cake@example.test` | Service provider | Own provider profile/bookings |
| Pearl Sound and Lights | `demo.sound@example.test` | Service provider | Own provider profile/bookings |
| Nakasero Blooms | `demo.florist@example.test` | Service provider | Own provider profile/bookings |

The seed is a data fixture, not evidence that these personas have been
physically browser-tested. Those journeys require the isolated accounts and
email verification to be completed first.
