# Interface layout review

This is a design review, not an Apple or Google certification. Scores are
subjective estimates on a five-point scale: spacing, card balance, arrangement,
input layout, and readability. N/A is excluded from the average.

| Page | Spacing | Cards | Arrangement | Inputs | Readability | Score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Budget, supplied production screenshots | 2 | 2 | 2 | 2 | 2 | 40% |
| Home, local desktop | 4 | 4 | 4 | N/A | 4 | 80% |
| Services, local desktop | 4 | 4 | 4 | N/A | 4 | 80% |
| About, local desktop | 4 | 4 | 4 | N/A | 4 | 80% |
| Sign in, local desktop after adjustment | 4 | 4 | 4 | 4 | 4 | 80% |
| Reset password, local desktop | 4 | 4 | 4 | 4 | 4 | 80% |
| Registration, local desktop | 4 | 4 | 4 | 4 | 4 | 80% |

The budget score describes the supplied screenshots **before** the changes.
The updated authenticated budget view has not been visually re-scored.
The local public pages were inspected at desktop width; this is not a
multi-device accessibility audit.

## Changes

- Align the event selector action with the input, not its helper text.
- Give the budget item editor a full-width section and collapse category entry.
- Replace dense category pills with separated financial rows.
- Arrange register filters in a responsive grid; present narrower registers
  as labelled rows and keep committed/actual amounts in each cost breakdown.
- Reduce sign-in heading size relative to its column and balance form spacing.
- Limit the landing hero's desktop height and clarify the last editorial row.

## Verification gaps

The Brave session exposed the production workspace, but native interaction
could not reliably navigate and capture every authenticated page. The local
browser had no authenticated session. Functions, checklist, timeline, meetings,
guests, team access, communications, vendors, documents, reports, account,
provider and admin workspaces therefore remain unscored. Public contact,
privacy and terms navigation and overflow were checked, but full visual
scoring was not completed. Recheck authenticated pages, mobile layouts and
the budget register with an authorized local test session before treating
the product-wide review as complete.

## Signed-in local follow-up

The in-chat browser was signed in and used to navigate the event workspace at
its narrow viewport. Budget, checklist, timeline, functions, guests, team
access, communications, documents, reports, meetings and vendors were opened
and scrolled. Some views were inspected at sampled positions rather than every
intermediate position. No records were edited or deleted during review.

| Page | Narrow-screen assessment | Result |
| --- | --- | --- |
| Budget | 4/5 | Compact two-column metrics and labelled register verified |
| Checklist | 4/5 | Replaced clipped table with labelled rows; verified |
| Vendors | 4/5 | Replaced clipped table with labelled rows; verified |
| Timeline | 3/5 | Readable, but long stacked action lists |
| Functions | 3/5 | Readable, but many full-width actions |
| Guests | 3/5 | Readable, but long stacked actions |
| Team access | 3/5 | Clear labels; lengthy form needs further review |
| Communications | 3/5 | Readable; many stacked actions |
| Documents | 3/5 | Clear empty state; summary initially showed loading placeholders |
| Reports | 3/5 | Readable after loading; long vertical summary |
| Meetings | 3/5 | Clear empty state; duplicated empty panels |

These are subjective sampled-layout scores, not full accessibility or
desktop certifications. Remaining 3/5 layouts need a dedicated pass. The
signed-in account did not provide admin or provider access; those views and
other viewport sizes remain unverified. A database connection error on the
vendor summary was also reproduced and corrected by disabling automatic
prepared statements for psycopg connections.
