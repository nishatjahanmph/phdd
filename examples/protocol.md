# Evaluation protocol: Missed follow-up visits (synthetic example)

## 1. Evaluation question
Which clients are likely to miss their next scheduled visit, and which recorded barrier goes with it?

## 2. Population and setting
Clients with a scheduled follow-up visit. Synthetic records; no real person is represented.

## 3. Outcome
missed_next = 1 when the next scheduled visit was not attended.

## 4. Intended use
Program staff use the result to decide whom to call first. It must not be used to delay, deny or reduce care.

## 5. Data authorization
Not needed: the example data are synthetic.

## 6. Data dictionary

| Variable | Label | Type | Allowed values or range | Required | Source | Sensitive |
|---|---|---|---|---|---|---|
| client_id | Client identifier | id |  | yes | registration | yes |
| visit_date | Date of the current visit | date | 2025-01-01 to 2026-12-31 | yes | scheduling system | no |
| age | Age in years | integer | 10 to 60 | yes | registration | no |
| language | Preferred language | category | English, Spanish, Navajo, Other | yes | intake form | yes |
| county_type | County of residence, by type | category | urban, rural, frontier | yes | derived from address | no |
| miles_to_clinic | Road miles from home to clinic | integer | 0 to 300 | yes | derived from address | no |
| has_ride | Has transportation to the clinic | category | yes, no | no | intake form | no |
| insured | Has health coverage | category | yes, no | yes | billing system | yes |
| prior_missed | Visits missed in the past 12 months | integer | 0 to 20 | yes | scheduling system | no |
| missed_next | Next scheduled visit was missed | category | 0, 1 | yes | scheduling system | no |

## 7. Sensitive variables
client_id, language, insured

## 8. Analysis plan
- Baseline: a transparent comparison (base rate or simple rule) reported next to any model.
- Validation: hold out the most recent records; report calibration as well as discrimination.
- Subgroups: report every result for each group the program serves, with group sizes.
- Limits: state what the data cannot show, including variables that are missing or not collected.

## 9. Known limitations
The reason for a missed visit is not recorded. Interpreter availability is not recorded.

