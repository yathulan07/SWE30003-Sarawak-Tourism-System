# SWE30003 A3 — testing coordination sheet (Trip Planning owner)

Fill in the real result and evidence path. **Do not mark untested cases as Passed.** This sheet covers each member's required evidence for the 30-point execution section and end-to-end integration; it does not shift their testing work onto the Trip Planning owner.

| Case | Owner | Action/input | Expected result | Result / evidence |
|---|---|---|---|---|
| TP-01 | You | Open an empty trip plan | Appropriate empty-state message | Screenshot needed |
| TP-02 | You | Add a Published listing | Added once; count increases | Manual screenshot already supplied |
| TP-03 | You | Add three unique listings | All three appear in insertion order | Manual screenshot already supplied |
| TP-04 | You | Move middle listing up/down | Order changes; list IDs unchanged | Manual screenshot already supplied |
| TP-05 | You | Remove listing | Entry disappears and counter decreases | Manual screenshot already supplied |
| TP-06 | You | Add same listing again | Duplicate rejected; count unchanged | Automated; capture screen or test output |
| TP-07 | You | Add 51st distinct listing | Reject; plan stays at 50 | Automated; capture test output |
| TP-08 | You | Add pending/withdrawn listing | Rejected | Automated; live DB still pending |
| TP-09 | You | Withdraw a previously saved listing | Warning and removal option | Mock test passed; live DB pending |
| TP-10 | You | Close/reopen browser | Ordered plan persists on same browser/profile | Manual verification pending |
| TP-11 | You | Submit without CSRF token | 400; no plan change | Automated passed |
| TP-12 | You | Malformed saved plan data | App recovers without server crash | Automated passed |
| DB-01 | Jiaqi | Install MySQL schema on empty DB | Tables, keys and constraints exist | Pending |
| DB-02 | Jiaqi | Invalid foreign key / duplicate username | DB rejects invalid data | Pending |
| AUTH-01 | Jiaqi | Valid/invalid staff login, logout | Session management and permissions | Pending |
| PUBLIC-01 | Michael | Search published listings by category/location/keyword | Correct results and empty results | Pending |
| PUBLIC-02 | Michael | Open listing details | Full details and external booking link | Pending |
| MGMT-01 | Adnan | Create/edit/submit listing | Data saved to MySQL | Pending |
| MGMT-02 | Adnan | Self-approval attempt | Rejected; status unchanged | Pending |
| MGMT-03 | Adnan | Separate staff approves/withdraws listing | Correct statuses and public visibility | Pending |
| FB-01 | Shania | Submit valid/invalid feedback | Validation, stored feedback | Pending |
| FB-02 | Shania | Change New→Reviewed→Addressed | State/handler changes saved | Pending |
| REP-01 | Shania | View listing and feedback reports | Correct totals from MySQL | Pending |
| INT-01 | All | Create → publish → public search → add to TripPlan → withdraw | Updated trip plan warning | Pending |
| INT-02 | All | Startup, home, valid inputs, invalid inputs, outputs, stopping | Demo evidence complete | Pending |

**Execution evidence standard:** Each owner supplies at least one initial screen, valid input/result, invalid input/error, and edit/delete/exit or reset where applicable. Capture the terminal startup/test output and explain the tested OS/browser/database. Place evidence under `docs/evidence/` with clear names and send the details to Shania for final PDF assembly.

**Current actual evidence:** Previous 14 tests passed in user's Windows PowerShell; later **25** passed in a separate test copy with an added adapter and simulated DB-shaped records. Neither set establishes live MySQL success. Avoid claiming the final 4-feature integrated application is already tested.
