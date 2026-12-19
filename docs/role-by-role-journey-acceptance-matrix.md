# Role-by-Role Journey Acceptance Matrix

| Role | Starting point | Intended journey | Required evidence | Current status |
| --- | --- | --- | --- | --- |
| Public visitor | `/` or `/packages` | Understand product → register/sign in | Visible public navigation and package data | Baseline PASS |
| Event owner | `/register` | Register → confirm → sign in → Early Access dashboard → create/manage event | Persisted account, entitlement, event and role checks | Automated Early Access coverage; physical retest pending deployment |
| Partner/co-owner | Invitation link | Accept → sign in → shared event | Membership and restricted owner actions | Blocked: second account required |
| Committee roles | Invitation/member flow | Access only permitted planning actions | Server-side mutation/read checks | Blocked: role fixtures required |
| Family/guest viewer | Event access flow | Read permitted event data only | Direct mutation rejection | Blocked: role fixtures required |
| Public invitee | Guest invitation | Open token → RSVP | Token-scoped public response | Existing feature; not retested in this increment |
| Service provider | Provider registration | Complete provider workspace → view own bookings | Provider isolation | Blocked: provider fixture required |
| Marketplace customer | Customer workspace | Browse/connect provider | Customer/provider isolation | Blocked: fixture required |
| Admin/staff roles | Protected admin/staff entry | View permitted operations | Role authorization | Blocked: authorized accounts required |

No blocked journey is reported as passed.
