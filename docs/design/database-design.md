# Database Design — Platform, Tenancy and Identity Tables

**Step 8** (SRS phase 2). Status: **waiting for the developer's final approval.**
Covers the 13 tables of SRS section 8, groups "Platform and Tenant" and "Identity and Access". Other tables (patients, billing, …) are designed just before their module is built.

---

## 1. The idea in one picture

Our software is like an **office building that we rent out**:

| Building | Our system | Table |
|---|---|---|
| Building owner (our company) | platform | — |
| A company renting an office | tenant = one hospital | `tenants` |
| A person with an ID card | user | `users` |
| Access card for one office | membership | `tenant_memberships` |
| Job title in that office | role | `roles`, `user_roles` |
| Doors a job title opens | permissions | `permissions`, `role_permissions` |
| Entry gate log | login history | `login_history` |
| Building owner's diary | platform audit log | `platform_audit_logs` |

---

## 2. The story

### 2.1 Our company sets up the system

Ravi works for **our company**. His row in `users` has `platform_role = super_admin`.

Developers have already filled these lists (the same on every server):

| Table | Rows |
|---|---|
| `countries` | `US`: USD, +1, en-US, "ZIP code" · `IN`: INR, +91, en-IN, Asia/Kolkata, "PIN code" |
| `regions` | `us` = USA server · `in` = India server |
| `permissions` | `patients.view`, `patients.create`, `prescriptions.create`, `lab_results.enter`, `billing.create_invoice`, … |

Ravi creates two hospitals. For each one, these rows are created together:

| Table | Sunrise Hospital (USA) | Lotus Hospital (India) |
|---|---|---|
| `tenants` | code `sunrise`, country `US`, region `us`, status `pending` | code `lotus`, country `IN`, region `in`, status `pending` |
| `tenant_settings` (copied from the country) | USD, en-US, `America/New_York`, `MM/DD/YYYY` | INR, en-IN, `Asia/Kolkata`, `DD/MM/YYYY` |
| `tenant_domains` | `sunrise.hms.com` | `lotus.hms.com` |
| `roles` | its own 9 roles: Tenant Owner, Hospital Admin, Doctor, Receptionist, Nurse, Lab Technician, Pharmacist, Billing Staff, Patient | its own copy of the same 9 roles |
| `role_permissions` | default permissions for each role | the same defaults (its own copy) |
| `platform_audit_logs` | "Ravi created Sunrise" | "Ravi created Lotus" |

Then Ravi activates both hospitals: `tenants.status` → `active`, plus one more `platform_audit_logs` row each.

Ravi has **no membership** in any hospital, so he can never see their patients.

### 2.2 The people

Every person below has **one row in `users`** (email, password, name). Each also has a `tenant_memberships` row for their hospital, and a `user_roles` row that links that membership to a role.

| Person | Hospital | Role | What the role lets them do (example permissions) |
|---|---|---|---|
| Mike | Sunrise (USA) | Tenant Owner | everything in Sunrise: settings, staff, roles |
| Priya | Lotus (India) | Hospital Admin | add staff (`members.manage`), change role permissions (`roles.manage`), edit settings |
| Anna | Sunrise **and** Lotus | Doctor | view patients, write prescriptions (`patients.view`, `prescriptions.create`) |
| Raj | Lotus | Receptionist | register patients, book appointments (`patients.create`, `appointments.create`) |
| Lisa | Sunrise | Nurse | record vital signs (`vitals.record`) |
| Arjun | Lotus | Lab Technician | enter lab results (`lab_results.enter`) |
| Tom | Sunrise | Pharmacist | dispense medicines (`pharmacy.dispense`) |
| Meera | Lotus | Billing Staff | create bills (`billing.create_invoice`) |
| John | Sunrise | Patient | see only his own released records (`own_records.view`) |

Anna works in **two** hospitals. She still has only **one** `users` row and one password, but **two** memberships:

| `tenant_memberships` | `user_roles` |
|---|---|
| Anna → Sunrise, `active` | Anna's Sunrise membership → Sunrise's Doctor role |
| Anna → Lotus, `active` | Anna's Lotus membership → Lotus's Doctor role |

### 2.3 Anna logs in

```text
┌──────────── HMS ─────────────┐
│ Email:    anna@mail.com      │
│ Password: ••••••••           │
├──────────────────────────────┤
│ Which hospital today?        │
│   ( ) Sunrise Hospital (USA) │
│   (•) Lotus Hospital (India) │
└──────────────────────────────┘
```

1. The server checks `users.email` and `users.password`, and that `users.is_active` is true.
2. It shows **only her own hospitals**, read from `tenant_memberships`. She picks Lotus.
3. It checks that her Lotus membership `status` is `active` and that the Lotus `tenants.status` is `active`.
4. It writes a `login_history` row: Anna, tenant Lotus, success, IP address, time. Lotus's admin Priya can see this row. Sunrise's admin cannot.
5. Now she works in Lotus: times in `Asia/Kolkata`, money in INR (from `tenant_settings`).

If she types a wrong password, a `login_history` row with `success = false` and `failure_reason = wrong_password` is written instead.

### 2.4 Anna opens the patient list

The server asks three questions:
1. Is her Lotus membership `active`? → `tenant_memberships.status`
2. Is Lotus `active`? → `tenants.status`
3. Does any of her Lotus roles have `patients.view`? → `user_roles` → `role_permissions`

All yes → she sees **only Lotus's patients**. Any no → "access denied".

### 2.5 A hospital changes its own role

Priya (Hospital Admin, Lotus) decides that Lotus doctors may also create bills. She adds `billing.create_invoice` to **Lotus's** Doctor role, which adds one row to `role_permissions`. Sunrise's Doctor role is a separate copy, so it does not change.

### 2.6 A hospital is suspended

Sunrise does not pay. Ravi suspends it:
- `tenants.status`: Sunrise → `suspended`
- `platform_audit_logs`: "Ravi suspended Sunrise, reason: unpaid bill"

Mike, Lisa, Tom and John can no longer use Sunrise. Anna can't either, but she **can still work at Lotus**. No data is deleted.

---

## 3. Tables and fields

Every table also has `id` (UUID), `created_at` and `updated_at`. The two log tables have no `updated_at`, because their rows never change.

### `countries` — country rules (global)
| Field | Used for |
|---|---|
| `code` (unique) | `US`, `IN` |
| `name` | United States, India |
| `calling_code` | +1, +91 |
| `default_currency`, `default_locale`, `default_timezone` | copied into `tenant_settings` when a hospital is created. Timezone is empty for the US, because the hospital must choose one |
| `default_measurement_system` | `customary` or `metric` |
| `state_label`, `postal_code_label` | words on address forms: "State", "ZIP code" or "PIN code" |
| `is_active` | only active countries can be chosen |

### `regions` — server regions (global)
| Field | Used for |
|---|---|
| `code` (unique) | `us` = USA server, `in` = India server |
| `name` | USA region, India region |
| `is_active` | only active regions can be chosen |

### `tenants` — hospitals (global list)
| Field | Used for |
|---|---|
| `code` (unique, never changes) | short name, e.g. `sunrise` |
| `name` | Sunrise Hospital |
| `country_id` → `countries` | which country rules apply |
| `region_id` → `regions` (never changes) | which server stores this hospital's data |
| `status` | `pending` → `active` ⇄ `suspended`; also `inactive`, `terminated`. Only `active` hospitals can be used. Data is never deleted |

### `tenant_settings` — one row per hospital
| Field | Used for |
|---|---|
| `tenant_id` (unique) | which hospital |
| `timezone`, `currency`, `locale`, `measurement_system`, `date_format` | how the hospital shows times, money and units. Copied from the country, then editable by the hospital admin |

### `tenant_domains` — web addresses
| Field | Used for |
|---|---|
| `tenant_id` | which hospital |
| `domain` (unique) | `sunrise.hms.com` |
| `is_primary` | the main address (at most one per hospital) |

A domain only *suggests* a hospital. It never gives access.

### `users` — people who can log in (global)
| Field | Used for |
|---|---|
| `email` (unique, lowercase) | login name |
| `password` | stored as a hash, never as plain text |
| `first_name`, `last_name` | name |
| `platform_role` | empty for normal people; `super_admin` for our company's admins (like Ravi). Gives no patient access |
| `is_active` | false = cannot log in (instead of deleting the user) |
| `is_staff`, `is_superuser` | access to the Django admin site (a developer tool only) |
| `last_login` | filled by Django |

### `tenant_memberships` — who works where
| Field | Used for |
|---|---|
| `tenant_id`, `user_id` (unique together) | "this person may use this hospital" |
| `status` | `invited`, `active`, `suspended`, `removed`. Only `active` works. Rows are never deleted |

### `roles` — job titles, one set per hospital
| Field | Used for |
|---|---|
| `tenant_id` | which hospital the role belongs to |
| `code` (unique per hospital, never changes) | what the code checks, e.g. `doctor` |
| `name` (unique per hospital) | what people see; the hospital may rename it |
| `description` | short text |
| `is_system` | true for the 9 default roles: they cannot be deleted |

### `permissions` — list of possible actions (global)
| Field | Used for |
|---|---|
| `codename` (unique) | what the API code checks, e.g. `patients.view` |
| `name` | "View patients" |
| `module` | groups them on screen, e.g. `patients` |

### `role_permissions` — what each role may do
| Field | Used for |
|---|---|
| `tenant_id` | which hospital (always the role's hospital) |
| `role_id`, `permission_id` (unique together) | "Lotus Doctor may `patients.view`" |

### `user_roles` — who has which role
| Field | Used for |
|---|---|
| `tenant_id` | which hospital (always the membership's hospital) |
| `membership_id`, `role_id` (unique together) | "Anna's Lotus membership is Doctor". It points to the membership, not the user, so a role works only for a member of that hospital. A person may have several roles |

### `login_history` — login diary, per hospital
| Field | Used for |
|---|---|
| `tenant_id` | the hospital logged in to. Empty if the attempt failed before a hospital was chosen; only platform admins see those rows |
| `user_id` | who. Empty if the email is unknown |
| `email_attempted` | the email that was typed |
| `success`, `failure_reason` | result, e.g. `wrong_password` |
| `ip_address`, `user_agent` | where from, and which app or browser |

### `platform_audit_logs` — our company's admin diary
| Field | Used for |
|---|---|
| `actor_id` | who did it (Ravi). Empty for automatic actions |
| `tenant_id` | which hospital it was about |
| `action` | e.g. `tenant.created`, `tenant.suspended` |
| `details` (JSON) | e.g. old status, new status, reason. Never patient data |
| `ip_address` | where from |

---

## 4. Relationships

```mermaid
erDiagram
    countries ||--o{ tenants : "rules for"
    regions ||--o{ tenants : "stores data of"
    tenants ||--|| tenant_settings : "has"
    tenants ||--o{ tenant_domains : "has"
    tenants ||--o{ tenant_memberships : "has"
    users ||--o{ tenant_memberships : "has"
    tenants ||--o{ roles : "has"
    roles ||--o{ role_permissions : "grants"
    permissions ||--o{ role_permissions : "used in"
    tenant_memberships ||--o{ user_roles : "has"
    roles ||--o{ user_roles : "given in"
    users ||--o{ login_history : "logs in"
    tenants ||--o{ login_history : "logged in to"
    users ||--o{ platform_audit_logs : "does"
    tenants ||--o{ platform_audit_logs : "about"
```

`||--o{` = one to many, `||--||` = one to one. GitHub draws this diagram as a picture.

---

## 5. Decisions

| Decision | Choice | Why |
|---|---|---|
| IDs | UUID on every table | cannot be guessed; USA and India servers never get the same ID |
| Users | one global `users` table; access through `tenant_memberships` | one person can work in several hospitals (SRS 5.3) |
| Roles | each hospital gets its own copy of the 9 roles *(developer)* | a hospital can change its roles without affecting others |
| Regions | USA and India servers *(developer)* | data residency (SRS 3.4) |
| Login history | kept per hospital *(developer)* | each hospital sees only its own logins |
| Deleting | no `is_deleted` flag; status fields instead, and the database blocks deleting rows that others point to (`PROTECT`) | hospital data must never disappear |
| `tenant_id` | on every hospital-owned table | the same isolation rule (Row-Level Security) on every table |
| Platform admins | `users.platform_role`, separate from hospital roles | they manage hospitals, never patients |
| Client input | the hospital a client names is only a request; the membership decides | SRS 3.2 |
| Table names | exactly as in the SRS (`users`, `tenants`, …) | the SRS, the docs and the database match |
| Times | stored in UTC; shown in the hospital's timezone | one clock for everything |

## 6. Left for later steps

- How the chosen hospital travels with each request (inside the JWT or in a header), and switching hospitals: Step 11 (login).
- Row-Level Security policies, and the lookups needed at login before a hospital is chosen: Step 12.
- A shared `users` table keeps names and emails in one place. If Indian data must legally stay on the India server, this must be decided before real patient data is stored (SRS 12).
- Patients who log in also get a `patient_users` link to their patient record (patient module).
- New permissions added by later modules are also given to the default roles of existing hospitals.

## 7. Build order

| Step | Builds | Django app |
|---|---|---|
| 9 | `users` (plus a shared base model with `id`, `created_at`, `updated_at`) and the first `migrate` | `apps.accounts` |
| 10 | `countries`, `regions`, `tenants`, `tenant_settings`, `tenant_domains`, `tenant_memberships`, `platform_audit_logs` | `apps.tenants` |
| 11 | login with JWT, `login_history` | `apps.accounts` |
| 12 | tenant isolation (no new tables) | — |
| 13 | `permissions`, `roles`, `role_permissions`, `user_roles` | `apps.rbac` |

Hospitals (Step 10) come before login (Step 11), because logging in means logging in to a hospital.
