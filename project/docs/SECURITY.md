# MediStore Security Engineering

This document describes controls that exist in the accompanying implementation. Counts in the requirements-engineering sections are intentionally exact.

## Security requirements engineering

### Assets — exactly 5

1. **Customer account data:** usernames, email addresses, password hashes, roles, and account state.
2. **Order and delivery data:** purchase records, encrypted delivery addresses, totals, and status.
3. **Product inventory:** catalogue, price, expiry, and authoritative stock quantity.
4. **Authentication/session secrets:** Flask session secret, Fernet key, CSRF tokens, and authenticated sessions.
5. **Business database integrity:** relational records and transaction consistency in SQLite.

### Threats — exactly 5

1. **Credential attack:** an attacker guesses passwords or reuses stolen credentials to impersonate a user.
2. **Injection/content attack:** crafted SQL-like or script input attempts to alter queries or execute in a browser.
3. **Broken authorization:** a customer changes identifiers or URLs to read another order or reach administration.
4. **Checkout tampering:** concurrent or malicious requests attempt negative stock, altered totals, or a partial order.
5. **Malicious upload/secret exposure:** a disguised image or traversal name attempts filesystem access, while insecure configuration could disclose keys.

### Security requirements — exactly 4

1. **SR-1 Identity assurance:** the system shall hash passwords with scrypt, use secure sessions, return generic login failures, rate-limit login, and lock an account for 15 minutes after three failures.
2. **SR-2 Enforced authorization:** every protected request shall authenticate server-side; admin routes shall require the admin role; order/cart resources shall enforce owner checks.
3. **SR-3 Trusted processing:** every state change shall require CSRF, validate type/length/format/range, use ORM queries and safely escaped output, and constrain uploads by name, signature, size, and destination.
4. **SR-4 Data and transaction protection:** sensitive delivery data shall use environment-keyed authenticated encryption, checkout shall commit atomically or roll back, production cookies shall require HTTPS, and errors shall disclose no internals.

## Abuse cases — exactly 4

### AC-1 SQL injection

- **Attacker:** unauthenticated visitor or customer.
- **Goal:** bypass login or manipulate catalogue/account records.
- **Attack scenario:** submit `' OR 1=1 --` in identity or search fields.
- **Impact:** unauthorized entry or database disclosure if interpreted as SQL.
- **Security control:** SQLAlchemy expressions bind values; search metacharacters are escaped; forms bound length; no concatenated SQL exists. Automated injection tests exercise login and search.

### AC-2 Cross-site scripting

- **Attacker:** malicious administrator/account holder who supplies stored content, or visitor crafting a reflected query.
- **Goal:** execute script in another user's browser.
- **Attack scenario:** save or reflect `<script>alert(1)</script>` as a product name or search term.
- **Impact:** session actions, false UI, or data exposure.
- **Security control:** Jinja automatic HTML escaping, no `safe` filter, server length validation, and text-context rendering. The stored-XSS test verifies encoded output.

### AC-3 Brute-force authentication

- **Attacker:** remote password guesser.
- **Goal:** take over a customer or administrator account.
- **Attack scenario:** repeatedly POST candidate passwords to login.
- **Impact:** account compromise and possible administrative control.
- **Security control:** generic errors, IP rate limit, scrypt verification, database failure counter, and 15-minute lock after three failures. Tests confirm the third failure locks the account.

### AC-4 Unauthorized resource access / IDOR

- **Attacker:** authenticated customer.
- **Goal:** read another customer's order/address or mutate another cart.
- **Attack scenario:** replace `/orders/7` with `/orders/8`, or post a foreign cart-item identifier.
- **Impact:** privacy breach or cart manipulation.
- **Security control:** owner comparison occurs after database retrieval and before rendering/mutation; admin is the only explicit order-view exception. IDOR tests expect 403.

## Security use cases — exactly 4

1. **SUC-1 Secure authentication:** registration validates identity/password format, login verifies a scrypt hash, rotates session state, applies lockout and rate limits, and logout clears state.
2. **SUC-2 Role-based authorization:** the reusable admin decorator combines login enforcement with a role assertion, protecting dashboard and every management action from manual URL access.
3. **SUC-3 Secure resource access:** cart mutation verifies `cart.user_id`; order detail verifies `order.user_id` unless the requester is admin, preventing guessed identifiers from granting access.
4. **SUC-4 Secure input processing:** Flask-WTF validates server-side, CSRFProtect covers modifying requests, SQLAlchemy binds query data, Jinja encodes output, and the upload utility constrains content and paths.

## STRIDE threat model

| STRIDE category | Concrete threat | Affected component | Mitigation |
|---|---|---|---|
| Spoofing | Password guessing impersonates a customer/admin | Login and session | Scrypt, generic errors, DB lockout, rate limiting, session clearing |
| Tampering | Quantity/price manipulation or partial checkout | Cart, inventory, order tables | Server prices and stock checks; one commit/rollback transaction; numeric validation |
| Repudiation | User disputes an order/status operation | Order timestamps/status and server logs | Database timestamps and actor-authenticated workflows; production structured event logging is a deployment control |
| Information Disclosure | IDOR reveals address/order or error reveals internals | Order detail, error handlers, encrypted column | Owner/RBAC checks, Fernet, generic 4xx/5xx pages, debug off |
| Denial of Service | Repeated login/search/upload requests exhaust resources | Flask endpoints and upload parser | Endpoint/default rate limits, 2 MB maximum request, bounded inputs; shared limiter storage in production |
| Elevation of Privilege | Customer manually opens `/admin` or submits admin POST | Admin blueprint | Server-side `admin_required` on every admin route plus CSRF |

Trust boundaries are browser → Flask request parsing/CSRF, Flask → SQLAlchemy/SQLite, and Flask → dedicated upload directory. No client-side state decides authorization, totals, price, or stock.

## DREAD risk assessment

Scale: 1 (low) to 10 (critical). Risk score is the arithmetic mean of Damage, Reproducibility, Exploitability, Affected Users, and Discoverability.

| Identified threat | D | R | E | A | Dv | Risk score | Priority |
|---|---:|---:|---:|---:|---:|---:|---|
| Credential attack | 9 | 8 | 7 | 7 | 9 | 8.0 | High |
| Injection/content attack | 9 | 8 | 6 | 8 | 8 | 7.8 | High |
| Broken authorization | 9 | 9 | 7 | 8 | 8 | 8.2 | Critical |
| Checkout tampering | 8 | 7 | 6 | 8 | 6 | 7.0 | High |
| Malicious upload/secret exposure | 8 | 6 | 6 | 7 | 7 | 6.8 | High |

The post-control scores would be lower, but these inherent scores guide test priority. IDOR/RBAC and atomic checkout consequently receive dedicated adversarial tests.

## Secure development lifecycle

### Secure design

The app-factory/blueprint architecture separates trust-sensitive operations. Data relationships, uniqueness, and foreign-key policies are explicit. The asset/threat analysis, STRIDE mapping, DREAD ranking, and four requirements above determine the controls and tests.

### Secure implementation

Server forms validate all user-controlled fields. Authentication uses scrypt and database lockout; decorators and owner checks implement authorization. Fernet provides authenticated encryption. ORM expressions avoid SQL concatenation. Checkout derives prices from the database and uses rollback on every recognized failure. Uploads receive random names after signature and destination validation.

### Secure testing

Pytest covers normal flows and attack simulations: bad credentials, lockout, RBAC, CSRF omission, injection strings, stored XSS, IDOR, traversal names, CRUD, successful checkout, encrypted recovery, inventory mutation, and rollback. Tests use a fresh in-memory database so outcomes are deterministic.

### Secure deployment

Production selects HTTPS-only cookies and never enables debug. Operators must use unique environment secrets, TLS at the reverse proxy, restricted file permissions, non-development identities, shared limiter storage, and a production WSGI server. Database/Fernet-key backups must be encrypted and restore-tested.

### Secure maintenance

Pin and routinely update dependencies after tests and vulnerability scanning. Centralize authentication/admin/checkout events without passwords, addresses, CSRF values, or keys. Review repeated 403/429/lockout events, patch discovered vulnerabilities, rotate secrets under an incident plan, retain encrypted backups, and periodically test restore and access revocation.

## Final security audit

| Checklist item | Where implemented | How it works | How tested |
|---|---|---|---|
| XSS protection | Jinja templates; WTForms | Autoescaping encodes stored/reflected text; no unsafe filter | Stored script payload must appear encoded |
| CSRF protection | `app/extensions.py`; every form | Global CSRFProtect checks modifying requests and hidden tokens | Tokenless registration returns 400 |
| IDOR protection | `routes/orders.py`, `routes/cart.py` | Compares current user to resource owner | Foreign order ID returns 403 |
| SQL injection protection | All route queries | SQLAlchemy binds values; search wildcards escaped | Login/search injection payloads fail safely |
| Path traversal protection | `security/uploads.py` | `secure_filename`, traversal rejection, UUID name, resolved-parent check | `../../secret.png` rejected |
| Input validation | `forms.py`; route boundary conversions | Type, required, length, regex, date, price, stock, status constraints | Form/CRUD/injection tests exercise constraints |
| Input sanitization | Auth/main/admin routes and templates | Whitespace normalization, lowercase email, filename normalization, output encoding | XSS and traversal tests |
| Authentication | `routes/auth.py`; Flask-Login | Scrypt verification and authenticated session | Good/bad login and logout tests |
| Authorization | Order/cart/admin routes | Login decorators plus resource checks | Admin denial and IDOR tests |
| RBAC | `security/authorization.py` | Role must equal `admin` server-side | Customer `/admin` returns 403 |
| Password hashing | `models/user.py` | Werkzeug scrypt; never reversible/plaintext | Successful verification in auth tests |
| Encryption | `security/encryption.py`; `Order` | Environment-keyed Fernet authenticated encryption | Checkout test decrypts saved address |
| Session security | `config.py`; login/logout | HttpOnly, SameSite Lax, production Secure, 30-minute lifetime, session clear | Login/logout integration test |
| Error handling | `app/__init__.py`; error template | Generic handlers for 400/401/403/404/429/500 | CSRF, RBAC, and IDOR status assertions |
| Rate limiting | `extensions.py`; auth routes | Default limits and stricter login/register limits | Configuration plus lockout integration; limiter disabled only in isolated tests |
| Account lockout | `routes/auth.py`; `User` fields | Third failure stores a 15-minute lock; admin toggle securely unlocks | Three-failure test inspects database |
| Secure database access | Models and route statements | ORM and constraints, no raw concatenated SQL | Injection and CRUD tests |
| Database transactions | `routes/cart.py` checkout | One session commit after all lines; exception rolls all back | Success and forced insufficient-stock rollback tests |
| Secure file upload | `security/uploads.py`; config | 2 MB cap, extension/signature match, dedicated directory, random name | Traversal/disguised-content test |
| Secure configuration | `config.py`; `.env.example` | Environment values; HTTPS production profile; startup fails closed | Factory test supplies isolated secrets |
| Debug disabled | All supplied configurations; `run.py` | Explicit `DEBUG=False` and `app.run(debug=False)` | Configuration review |
| Secrets outside source code | `.gitignore`; env loader; generator | Unique `.env`, ignored by Git; no application secret constant | Startup requires injected keys; repository scan during audit |

Audit result: the checklist maps to implemented code and tests. No known critical vulnerability remained after the final test run. Deployment-only responsibilities are stated as such rather than claimed as application code.
