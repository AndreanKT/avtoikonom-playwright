# avtoikonom — Playwright E2E Test Suite

End-to-end tests for **https://dev.admin.avtoikonom.com** written in Python
with Playwright, strictly OOP, pipeline-ready.

---

## Project layout

```
avtoikonom/
├── config/
│   └── settings.py          # All env-driven settings
├── pages/
│   ├── base_page.py         # BasePage: navigate(), expect_url_contains()
│   ├── login_page.py        # Login form (type="login" — see DOM pitfalls)
│   └── partners_page.py     # Full CRUD + validation-error assertions
├── tests/
│   ├── conftest.py          # Session auth, fresh page, API context, screenshot hook
│   ├── test_partners.py           # Original happy-path smoke (creates + logouts)
│   ├── test_partners_negative.py  # 6 × validation / rejection tests
│   ├── test_partners_edge.py      # 6 × boundary / encoding tests
│   ├── test_partners_happy.py     # 6 × happy-path variations
│   ├── test_security_ui.py        # XSS, SQLi, IDOR, clickjacking header check
│   ├── test_security_headers.py   # Broken auth, brute-force, HSTS, nosniff, XFO
│   ├── test_api.py                # API schema, SQLi payload, graceful errors, perf
│   └── test_smoke_production.py   # Read-only smoke tests, safe for production
├── utils/
│   ├── helpers.py           # unique_name(), random_contact_name(), random_description()
│   ├── logger.py            # TestLogger: structured log + screenshot_on_failure()
│   └── schemas.py           # Pydantic models for API response validation
├── test_data/
│   └── logo.png
├── reports/                 # HTML report, JUnit XML, screenshots, logs (git-ignored)
├── pytest.ini
├── requirements.txt
└── .env
```

---

## Quick start

```bash
# 1 — Install dependencies
pip install -r requirements.txt
playwright install chromium

# 2 — Copy env file and fill in credentials
cp .env.example .env   # or edit .env directly

# 3 — Run the full suite
pytest

# 4 — Run only smoke tests (production-safe)
pytest -m smoke

# 5 — Run a single file
pytest tests/test_partners_negative.py -v

# 6 — Run with visible browser for debugging
HEADLESS=false pytest tests/test_partners_happy.py

# 7 — Run and keep all screenshots on failure
pytest --tb=short
```

Reports are written to `reports/report.html` and `reports/junit.xml`.
Screenshots on failure land in `reports/screenshots/`.

---

## Environment variables (`.env`)

| Variable | Default | Description |
|---|---|---|
| `BASE_URL` | `https://dev.admin.avtoikonom.com` | App base URL |
| `API_BASE_URL` | same as BASE_URL | API host (if separate) |
| `USER_EMAIL` | `test_qa@example.com` | Test account email |
| `USER_PASSWORD` | `test_qa@example.com` | Test account password |
| `HEADLESS` | `true` | Run browser headlessly |
| `SLOW_MO` | `0` | Playwright slow-mo in ms |
| `RESPONSE_THRESHOLD_MS` | `3000` | Max acceptable API latency |

---

## CI pipeline integration

Add this step to your pipeline:

```yaml
- name: Run E2E tests
  run: |
    pip install -r requirements.txt
    playwright install chromium --with-deps
    pytest --tb=short
  env:
    BASE_URL: ${{ secrets.E2E_BASE_URL }}
    USER_EMAIL: ${{ secrets.E2E_USER_EMAIL }}
    USER_PASSWORD: ${{ secrets.E2E_USER_PASSWORD }}
    HEADLESS: "true"
```

JUnit XML at `reports/junit.xml` is compatible with GitLab CI artifact
reports and GitHub Actions test-results actions.

Flaky tests are automatically retried up to **2 times** with a 1-second delay
(`pytest-rerunfailures` — configured in `pytest.ini`).

---

## Test markers

| Marker | Purpose |
|---|---|
| `smoke` | Production-safe sanity checks |
| `partners` | Partner CRUD tests |
| `negative` | Validation / rejection tests |
| `edge` | Boundary and encoding tests |
| `happy` | Happy-path variations |
| `security` | XSS, SQLi, IDOR, header checks |
| `api` | Pure HTTP API layer tests |

Run a single marker:
```bash
pytest -m "negative or edge" -v
pytest -m "not security" -v
```

---

## DOM pitfalls and decisions made

### `input[type="login"]` (non-standard)
The email field on the login form uses `type="login"` instead of the standard
`type="email"` or `type="text"`.  Playwright's `get_by_role("textbox")` does
**not** match this field.  The locator `input[type="login"]` was discovered via
`codegen` and is the only reliable selector.  Do not change it to a role-based
selector without retesting.

### Ant Design dropdown timing
`select_services()` adds a 300 ms `wait_for_timeout` between each option click.
Without this delay, Ant Design re-renders the option list mid-selection and the
second click lands on the wrong item or is lost entirely.  This was observed
consistently with three or more services.

### Address autocomplete
`fill_address()` types the query, waits 1 000 ms for the geocoder API response,
then sends `ArrowDown + Enter`.  The geocoder is an external service; on slow
networks the wait may need increasing via `SLOW_MO`.

### Session scope
`authenticated_page` is `scope="session"` — one login per test process.  The
`partners_page` fixture navigates to `/partners` before every test (a full
`page.goto()`) to reset modal/form state left by the previous test.  Do **not**
rely on test ordering for UI state.

### `save_button` vs `save_image_button`
There are two "Запази" buttons in the form:
- `.first` — submits the partner record.
- `.nth(1)` — confirms the image crop dialog.

Calling `.first` without uploading an image is safe.  Calling `.nth(1)` when
no image dialog is open throws a timeout.  Always call `upload_image()` before
`save_image()`.

### Logout isolation
`test_partners.py::test_create_partner_successfully` calls `logout()` at the
end, which would break any test running after it that relies on the shared
session.  All new test files avoid calling `logout()`.  If test ordering
matters in your pipeline, place `test_partners.py` last or remove the `logout()`
call from it.

### API endpoint assumptions
`test_api.py` targets `/api/partners`.  If the actual API prefix differs
(e.g. `/api/v1/partners`), set `API_BASE_URL` accordingly or update
`_PARTNERS_ENDPOINT` in `test_api.py`.

### Security header tests — advisory
`test_sec_hdr_003_brute_force_lockout_after_repeated_failures` and the HSTS /
nosniff tests are **advisory**: they assert the presence of security headers
that are typically set at the CDN / load-balancer layer, not by the application
itself.  These tests will fail if the test environment strips such headers.
Mark them `xfail` if the environment is known to lack a TLS terminator.

### Pydantic schema tolerance
`PartnerListResponse` accepts both `{data: [...], meta: {...}}` and plain-list
bodies so the schema tests do not break if the API paginates differently.
Unknown extra fields are silently ignored (`model_config` defaults to
`extra="ignore"` in Pydantic v2).

---

## Adding new tests

1. Create `tests/test_<feature>.py`.
2. Subclass nothing — create a plain `class Test<Feature>:` with methods
   starting with `test_`.
3. Use the `partners_page` fixture for form tests or `fresh_page` for
   unauthenticated scenarios.
4. Prefix the method name with a numeric ID:
   `test_neg_007_…`, `test_edge_007_…`, etc.
5. Add the appropriate marker (`@pytest.mark.negative`, etc.).
6. Run `pytest --collect-only` to verify the test ID appears correctly in CI.
