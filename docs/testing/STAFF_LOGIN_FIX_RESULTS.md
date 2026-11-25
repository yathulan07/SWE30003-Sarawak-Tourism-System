# Staff login integration regression results

Verified 24 November 2026 using the latest ZIP supplied in this conversation, `SWE30003-Sarawak-Tourism-System-main(2).zip`, plus this patch. All 155 source files in this upload are byte-for-byte identical to main(1); the fix applied cleanly and the full suite was rerun on the updated main(2) project.

## Result

**81 tests passed in 9.237 seconds, with no failures, errors or skips.** This includes 47 portable tests and 34 tests using real MySQL. Full output: [STAFF_LOGIN_TEST_OUTPUT.txt](STAFF_LOGIN_TEST_OUTPUT.txt).

Environment: Linux, Python 3.12.14, MySQL Community Server 8.4.13, Flask 3.1.3, mysql-connector-python 9.7.0, argon2-cffi 25.1.0 and python-dotenv 1.2.4. The MySQL suite created and removed only its own randomly named disposable database.

## What was reproduced and changed

- A sample-mode login form accepted credentials but could never call MySQL SessionManager, then reported them as incorrect. It now shows an unavailable message without a password form.
- Sample-mode role buttons and old preview-role cookies could authorize staff/admin pages. The buttons and endpoint are removed, the compatibility helper always denies, and old role cookies are discarded.
- The supplied ZIP contains a second standalone Flask UI whose authentication function always returns None. That archived app now refuses startup with the correct repository-root location.
- The normal launcher selects MySQL/preview=false even when an inherited shell contains sample/preview=true. Public preview remains an explicit separate choice and cannot authenticate staff.
- The real login form posts username, password, CSRF and the validated return path to the canonical staff route. The legacy login URL delegates to the same handler with CSRF enforcement.

The seven new portable regression tests failed on the pre-fix snapshot and passed after the changes. SessionManager's Argon2 password hashing, token creation and database schema were retained; no plaintext-password fallback or database reset was added.

## Real authentication checks

| Check | Verified outcome |
| --- | --- |
| CLI-created demo.admin through rendered form | Administrator authenticated; protected accounts page accessible. |
| Username case/outer whitespace and password spaces | Username normalized; password preserved exactly. |
| CLI password reset through rendered form | Old sessions revoked; old password rejected; new password accepted. |
| ManagementUser permissions | Staff pages allowed; Accounts returns 403. |
| Administrator role changes and disabled accounts | Database changes take effect for existing sessions. |
| Real HTTP browser-style cookie jar | Login redirect, persisted staff cookie, live role denial and logout all verified. |
| Session expiry, tampering and application restart | Existing regression coverage passes; genuine sessions survive restart and are revalidated. |
| Rendered logout form | Server session revoked and staff cookie removed; anonymous trip-plan preservation still passes. |
| CSRF and legacy login URL | Valid forms authenticate; missing tokens are rejected. |
| Password reflection and external return URL | Password is not echoed; off-site redirect is rejected. |
| auth-check diagnostic | Reports effective configuration; accepts/rejects real credentials; leaves no diagnostic session and does not print passwords/hashes. |
| Normal launcher with stale preview environment | Starts MySQL and successfully authenticates through real HTTP. |

## Limits and review

GitHub returned 404 for this repository through the connected account, so current remote main, branch mergeability and a pull request could not be verified. These results apply to the supplied snapshot with the patch. Recheck it against the current merged branch before merging.

Windows batch files support both known virtual-environment layouts but were not double-click tested on Windows. HTTP tests used a cookie jar rather than a graphical browser. Other members' listing/feedback/report implementations are outside this authentication fix.
