# Database/authentication validation

Completed 24 November 2026, Malaysia time.

## Actual result

**66 tests passed; no failures and no skipped tests in the live-MySQL run.**

| Suite | Tests | Result |
| --- | ---: | --- |
| Existing starter/UI/Trip Planning suites | 25 | Passed |
| New database/authentication boundary tests | 15 | Passed |
| New tests using a real MySQL server | 26 | Passed |
| Total | 66 | Passed |

The full output is in DATABASE_AUTH_TEST_OUTPUT.txt. The live run completed in 5.189 seconds. MySQL Community Server 8.4.13 ran locally against its own data directory. The test suite created a separate random schema and dropped only that schema afterward. It did not use a mock database or touch the team's database.

Environment: Linux, Python 3.12.14, Flask 3.1.3, mysql-connector-python 9.7.0, argon2-cffi 25.1.0 and python-dotenv 1.2.4. Windows commands are documented, but native Windows execution was not performed here.

## Coverage

- Real import of all six schema tables.
- Unique username, invalid role/status, foreign-key and duplicate-image-order rejection.
- UTC/strict SQL connection settings and refusal to initialize an occupied schema.
- Published-only public search/detail, filters, SQL-injection-shaped input, literal wildcards, image order, contact fallback and optional fields.
- Shared MySQL listing IDs for trip add/remove/reorder/duplicate prevention.
- Rejection of unpublished/missing items and fresh title/withdrawal updates for saved trips.
- Concealment of private draft edits and cookie persistence across an application restart.
- Correct, incorrect, unknown-user and disabled-account login.
- Password hashing, hash-only session storage, HttpOnly cookie, expiry, sliding timeout, logout and revocation.
- Staff/admin permissions, current-role changes, forged preview state and token rejection.
- CSRF rejection, preview login disabled in MySQL mode and safe post-login redirects.
- Local account creation and duplicate handling.
- The original 50-item and other TripPlan regression checks.

pip check found no broken dependencies. git diff --check found no whitespace errors before packaging.

## Reproduce

See ../integration/DATABASE_AUTH_SETUP.md for Windows commands. The live test account needs permission to create/drop a disposable database. RUN_MYSQL_TESTS=1 opts in; ordinary unittest discovery passes the 40 portable tests and explicitly skips the 26 live tests.

## Limits of this evidence

This confirms Jiaqi's database/authentication implementation against the uploaded snapshot. It does not prove that the latest remote main matches that snapshot. GitHub still returned 404 to the connected account, so nothing was pushed and GitHub's Able to merge status was not verified.

The suite exercises rendered Flask routes through Flask's test client. It does not claim manual browser testing, real-browser close/reopen evidence, production hosting or the completion of other members' listing/feedback/report write workflows. The original TripPlan domain file was not changed.
