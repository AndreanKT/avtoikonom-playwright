# Security Bug Reports — avtoikonom.com (dev)
**Project:** dev.admin.avtoikonom.com  
**Tester:** QA Automation  
**Date:** 2026-05-10  
**Test Suite:** Playwright Python E2E — Security Suite  

---

## BUG-SEC-001 — No Brute Force Protection on Login Endpoint

**Priority:** P1 — Critical  
**Severity:** High  
**Status:** Open  
**Test ID:** TC-SEC-HDR-003  

### WHERE
`POST https://dev.api.avtoikonom.com/auth/login`  
Login page: `https://dev.admin.avtoikonom.com/login`

### WHY
The login endpoint does not implement rate limiting, account lockout, or CAPTCHA after repeated failed authentication attempts. An attacker can perform unlimited brute-force or credential stuffing attacks without any throttling mechanism. After 6 consecutive failed login attempts the server continues to return `400 Bad Request` with no protective response (`429 Too Many Requests` is never triggered and no CAPTCHA appears).

**Risk:** Unauthorized access to admin accounts via automated password guessing.

### WHICH — Steps to Reproduce
1. Navigate to `https://dev.admin.avtoikonom.com/login`
2. Submit invalid credentials 6 times in rapid succession
3. Observe that each attempt returns HTTP 400 with no lockout, delay, or CAPTCHA

**Expected:** After N failed attempts (e.g. 5), the API should return `429 Too Many Requests` or display a CAPTCHA challenge.  
**Actual:** Every attempt returns `400` — no rate limiting detected.

---

## BUG-SEC-002 — Missing X-Frame-Options Header (Clickjacking)

**Priority:** P2 — High  
**Severity:** Medium  
**Status:** Open  
**Test ID:** TC-SEC-HDR-004, TC-SEC-UI-006  

### WHERE
All HTTP responses from `https://dev.admin.avtoikonom.com`  
Verified on: `/login`, `/partners`

### WHY
The application does not set the `X-Frame-Options` response header and does not include a `frame-ancestors` directive in the `Content-Security-Policy` header. This allows any third-party website to embed the admin panel inside an `<iframe>`. An attacker can construct a page with a transparent iframe overlaid on a deceptive UI, tricking authenticated users into performing unintended actions (clickjacking).

**Risk:** Authenticated admin users can be manipulated into creating, modifying, or deleting partner records without their knowledge.

### WHICH — Steps to Reproduce
1. Open browser DevTools → Network tab
2. Navigate to `https://dev.admin.avtoikonom.com/login`
3. Inspect response headers of the main document request
4. Observe that `X-Frame-Options` is absent and `Content-Security-Policy` contains no `frame-ancestors` directive

**Expected:** Response header `X-Frame-Options: DENY` or `X-Frame-Options: SAMEORIGIN`  
**Actual:** Header is missing entirely. `X-Frame-Options=''`, `CSP=''`

---

## BUG-SEC-003 — Missing Strict-Transport-Security (HSTS) Header

**Priority:** P2 — High  
**Severity:** Medium  
**Status:** Open  
**Test ID:** TC-SEC-HDR-005  

### WHERE
All HTTP responses from `https://dev.admin.avtoikonom.com`  
Verified on: `/login`

### WHY
The `Strict-Transport-Security` (HSTS) header is not present in server responses. Without HSTS, browsers do not enforce HTTPS on subsequent visits, leaving the door open for SSL stripping and man-in-the-middle (MITM) attacks on the first connection or after cookie expiry. A network attacker on the same Wi-Fi can downgrade the connection to HTTP and intercept session tokens.

**Risk:** Session hijacking and credential theft via MITM on unprotected networks.

### WHICH — Steps to Reproduce
1. Open browser DevTools → Network tab
2. Navigate to `https://dev.admin.avtoikonom.com/login`
3. Inspect response headers of the main document request
4. Search for `Strict-Transport-Security` header

**Expected:** `Strict-Transport-Security: max-age=31536000; includeSubDomains`  
**Actual:** Header is missing entirely.

---

## BUG-SEC-004 — Missing X-Content-Type-Options Header

**Priority:** P3 — Medium  
**Severity:** Low  
**Status:** Open  
**Test ID:** TC-SEC-HDR-006  

### WHERE
All HTTP responses from `https://dev.admin.avtoikonom.com`  
Verified on: `/login`

### WHY
The `X-Content-Type-Options: nosniff` header is absent. Without it, older browsers may perform MIME-type sniffing and interpret a resource with an incorrect `Content-Type` as a different file type (e.g., a text file interpreted as JavaScript). This can enable MIME confusion attacks where uploaded or linked content is executed as a script.

**Risk:** MIME confusion attacks; potential script execution from uploaded files served with wrong content-type.

### WHICH — Steps to Reproduce
1. Open browser DevTools → Network tab
2. Navigate to `https://dev.admin.avtoikonom.com/login`
3. Inspect response headers
4. Search for `X-Content-Type-Options` header

**Expected:** `X-Content-Type-Options: nosniff`  
**Actual:** Header is missing. Got: `''`

---

## BUG-SEC-005 — Stripe Session Cookie Missing HttpOnly Flag

**Priority:** P2 — High  
**Severity:** Medium  
**Status:** Open  
**Test ID:** TC-SEC-COOKIE-001  

### WHERE
Cookie: `__stripe_sid`  
Domain: `.dev.admin.avtoikonom.com`  
Set on: login / page load

### WHY
The `__stripe_sid` cookie is set without the `HttpOnly` flag (`httpOnly: false`). This means the cookie value is accessible via `document.cookie` in JavaScript. If a Cross-Site Scripting (XSS) vulnerability exists anywhere in the application (even a future one), an attacker can steal this cookie and potentially hijack the Stripe session or use it for further attacks.

**Risk:** Cookie theft via XSS; potential compromise of Stripe payment session.

**Observed cookie attributes:**
```
name: __stripe_sid
httpOnly: false   ← VULNERABILITY
secure: true
sameSite: Strict
```

### WHICH — Steps to Reproduce
1. Open browser DevTools → Application → Cookies
2. Navigate to `https://dev.admin.avtoikonom.com` and log in
3. Find the `__stripe_sid` cookie
4. Observe that `HttpOnly` is unchecked/false
5. Confirm via console: `document.cookie` returns the `__stripe_sid` value

**Expected:** `__stripe_sid` cookie should have `HttpOnly` flag set to `true`  
**Actual:** `httpOnly: false` — cookie is accessible via JavaScript

---

## BUG-SEC-006 — No HSTS / Clickjacking Protection Verified at Application Level

**Priority:** P2 — High  
**Severity:** Medium  
**Status:** Open  
**Test ID:** TC-SEC-UI-006  

### WHERE
Application-level response headers captured during browser navigation  
`https://dev.admin.avtoikonom.com/login`

### WHY
End-to-end browser navigation confirms that no clickjacking protection headers are delivered to the client browser. Unlike BUG-SEC-002 which was detected via API-level header inspection, this finding confirms the issue persists at the full browser navigation level — meaning CDN, reverse proxy, or middleware layers are also not adding the required headers. The complete absence of both `X-Frame-Options` and `Content-Security-Policy: frame-ancestors` at the browser level exposes all authenticated users to UI redressing attacks.

**Risk:** All authenticated admin users are vulnerable to clickjacking via any third-party website embedding the application in an iframe.

### WHICH — Steps to Reproduce
1. Register a `response` event listener in Playwright (or DevTools)
2. Navigate to `https://dev.admin.avtoikonom.com/login` via full browser load
3. Collect all response headers from requests to the app domain
4. Search for `x-frame-options` and `content-security-policy` with `frame-ancestors`

**Expected:** At least one of: `X-Frame-Options: DENY` or `Content-Security-Policy: frame-ancestors 'self'`  
**Actual:** Both headers absent. `X-Frame-Options=''`, `CSP frame-ancestors=''`

---

## Summary Table

| Bug ID | Title | Priority | Severity | Test ID |
|--------|-------|----------|----------|---------|
| BUG-SEC-001 | No Brute Force Protection | P1 Critical | High | HDR-003 |
| BUG-SEC-002 | Missing X-Frame-Options (Clickjacking) | P2 High | Medium | HDR-004, UI-006 |
| BUG-SEC-003 | Missing HSTS Header | P2 High | Medium | HDR-005 |
| BUG-SEC-004 | Missing X-Content-Type-Options | P3 Medium | Low | HDR-006 |
| BUG-SEC-005 | Stripe Cookie Missing HttpOnly | P2 High | Medium | COOKIE-001 |
| BUG-SEC-006 | No Clickjacking Protection (Browser Level) | P2 High | Medium | UI-006 |