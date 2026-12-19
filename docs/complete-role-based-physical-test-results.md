# Role-Based Physical Test Results

This record does not claim a role journey passed without a real browser session
and an authorized account.

| Role/journey | Result | Reason |
| --- | --- | --- |
| Public visitor | PASS (baseline) | Production package page opened without authentication. |
| Registration | NOT YET TESTED after Early Access deployment | Requires a fresh controlled browser account and confirmation flow. |
| Event owner | NOT YET TESTED after Early Access deployment | Requires a confirmed controlled account. |
| Partner/co-owner | BLOCKED | Requires a second controlled account and invitation acceptance. |
| Committee chair/member | BLOCKED | Requires authorized controlled role fixtures. |
| Family viewer | BLOCKED | Requires authorized controlled role fixture. |
| Guest viewer | BLOCKED | Requires authorized controlled role fixture. |
| Public guest invitee | NOT YET TESTED in this increment | Requires a live invitation token and controlled recipient. |
| Service provider | BLOCKED | Requires a controlled provider account and provider data. |
| Marketplace customer | BLOCKED | Requires a controlled marketplace journey fixture. |
| Super administrator | BLOCKED | Requires an authorized admin account. |
| Platform administrator | BLOCKED | Requires an authorized admin account. |
| Operations manager | BLOCKED | Requires an authorized staff account. |
| Support agent | BLOCKED | Requires an authorized staff account. |
| Staff viewer | BLOCKED | Requires an authorized staff account. |

These limitations are account-access limitations, not reasons to weaken access
controls or create fake successful verification.
