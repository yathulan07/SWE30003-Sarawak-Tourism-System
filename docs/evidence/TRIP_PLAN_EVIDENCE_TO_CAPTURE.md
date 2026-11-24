# Evidence collection — Yathulan's Trip Planning

Save screenshots to your local project (or shared report workspace) with names that identify each scenario. These files are planned; not yet captured by this pack.

| Screenshot filename | Show |
|---|---|
| `TP01_empty.png` | Empty Trip Plan page |
| `TP02_added.png` | Listing added + green message + count 1 |
| `TP03_multiple.png` | Three different listings in plan |
| `TP04_reordered.png` | Same IDs in changed order + message |
| `TP05_removed.png` | Two remaining after removing one |
| `TP06_duplicate_rejected.png` | Duplicate warning (or test output) |
| `TP07_limit_rejected.png` | Automated test `test_limit_prevents_51st_item` or a seeded 50-ID test fixture |
| `TP08_withdrawn.png` | Database-backed withdrawn listing warning; NOT satisfied by a mock-only screenshot |
| `TP09_browser_restart.png` | Ordered plan after browser restart, same browser profile |
| `TP10_tests.png` | PowerShell full unittest summary (25 tests once patch applied) |
| `TP11_mysql_link.png` | Demonstrate correct MySQL-backed published listing and staff withdrawal integration |

## Manual tests to do today

1. Add the same listing twice and verify a warning and unchanged count.
2. With several items saved, close **all** Chrome windows (not just a tab), reopen the same Chrome profile, and verify the ordered plan is retained. Cookies may not persist if browser is configured to clear site data.
3. Take screenshots of the 14-test or 25-test summary in PowerShell after a clean run, with project path and test command visible.
4. Verify GitHub Desktop has **Push origin** completed and the remote `main` contains the files (not just zero local changes).

## Still dependent on teammates

Do not manufacture a screenshot for the real MySQL withdrawal scenario. Ask Jiaqi/Adnan to provide an actual published→withdrawn record transition once their backends are ready, then use it for your test and final evidence.
