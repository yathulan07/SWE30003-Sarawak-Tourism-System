# Jiaqi's database and authentication setup

Prepared for Jiaqi's assigned working branch, updated 24 November 2026 against the supplied main(2) ZIP. This implementation uses the supplied six-table MySQL v0.1 schema without changing its tables, fields, keys, statuses or roles.

## 1. Install Python dependencies

Use Python 3.10 or later (tested with Python 3.12.14). Open PowerShell in the project folder on your assigned branch:

~~~powershell
python -m venv .venv
$projectPython = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $projectPython)) { $projectPython = ".\.venv\bin\python.exe" }
if (-not (Test-Path $projectPython)) { throw "Virtual environment was not created. Check your Python installation." }
& $projectPython -m pip install -r requirements.txt
~~~

These steps create the virtual environment and install the requirements requested by the group leader. If the Windows `py` launcher is installed, `py -m venv .venv` is equivalent to the first command. Jiaqi's installation uses `python`. You do not need to activate the virtual environment when using its Python executable directly.

Some Windows Python distributions, including Jiaqi's tested installation, create `.venv\bin\python.exe` instead of `.venv\Scripts\python.exe`. The variable above selects the path that exists. Keep the same PowerShell window open for the commands below, or set `$projectPython` again in a new window. The updated `start.bat` detects both layouts.

## 2. Start MySQL and create the application database

Install/start MySQL Community Server 8.4. Use MySQL Workbench or the mysql command-line client with your own database administrator account. MySQL Workbench alone is not the database server.

For a NEW installation only, run the following, replacing the password placeholder locally:

~~~sql
CREATE DATABASE sarawak_tourism
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'sarawak_app'@'localhost'
  IDENTIFIED BY 'REPLACE_WITH_YOUR_OWN_DATABASE_PASSWORD';
GRANT ALL PRIVILEGES ON sarawak_tourism.* TO 'sarawak_app'@'localhost';
~~~

The grant is restricted to this application's database. If you already have a database/user, reuse its settings rather than recreating it. Do not drop an existing database.

This project targets MySQL 8.4. XAMPP's bundled MariaDB is a different database product and was not used for these tests.

## 3. Configure .env

~~~powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
& $projectPython -c "import secrets; print(secrets.token_hex(32))"
~~~

Open .env in your editor. Put the generated value in FLASK_SECRET_KEY and fill in your local MySQL settings:

~~~dotenv
FLASK_SECRET_KEY=PASTE_YOUR_GENERATED_KEY_HERE
DATA_BACKEND=mysql
UI_PREVIEW=false
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=sarawak_tourism
DB_USER=sarawak_app
DB_PASSWORD=YOUR_DATABASE_PASSWORD
STAFF_SESSION_MINUTES=30
SESSION_COOKIE_SECURE=false
FLASK_DEBUG=false
~~~

Keep the secret key stable across restarts so existing trip-plan cookies remain valid. .env is ignored by Git. For passwords containing spaces or #, quote the value using python-dotenv's .env format.

SESSION_COOKIE_SECURE=false is for a local HTTP demonstration. Set it to true when the site is served through HTTPS. For a remote database with a private CA, set DB_SSL_CA to the local CA file; certificate and hostname verification are then enabled.

## 4. Install/check the schema and create staff accounts

If the six tables have ALREADY been imported, skip init-db and run db-check.

~~~powershell
& $projectPython -m flask --app run init-db
& $projectPython -m flask --app run db-check
& $projectPython -m flask --app run create-staff --username jiaqi.admin --name "Jiaqi Hu" --role Administrator
& $projectPython -m flask --app run create-staff --username reviewer --name "Team Reviewer" --role ManagementUser
~~~

Account creation asks for a password twice through a hidden prompt. Use 12-128 characters. There are no default application accounts or passwords.

init-db refuses any non-empty database. It never drops tables or inserts sample listings. MySQL DDL is not transactional as a whole: if an import fails part-way, inspect that new database before retrying; init-db will refuse the partial schema.

Operator commands for account maintenance:

~~~powershell
& $projectPython -m flask --app run reset-staff-password --username reviewer
& $projectPython -m flask --app run set-staff-active --username reviewer --inactive
& $projectPython -m flask --app run set-staff-active --username reviewer --active
~~~

Password and active-status changes revoke all sessions for that account. These commands are for a trusted local operator with database access. The web Accounts screen lists accounts for administrators; it is not a complete account-management form.

## 5. Start the existing website

Double-click `start.bat` in the repository root. It selects MySQL and disables UI preview for this launch, even if an old shell contains preview flags. The browser opens only after the server is listening. Keep the terminal window open.

For direct Python startup using your existing environment/.env configuration:

~~~powershell
& $projectPython run.py
~~~

Open http://127.0.0.1:5000/ and http://127.0.0.1:5000/staff/login. Sign in with the username you created, not an email address. Stop the development server with Ctrl+C.

Use the root containing `app`, `sql`, `tests` and this guide. The nested `sarawak-tourism (1)/sarawak-tourism` folder is an archived UI prototype and now refuses startup. Its old authentication stub is not the integrated website.

For an existing account, check the exact configuration and credentials without resetting its password:

~~~powershell
& $projectPython -m flask --app run auth-check --username demo.admin
~~~

The command prints the application root, effective backend/preview flags and database target, asks for the password through a hidden prompt, and verifies it through SessionManager. It creates and immediately revokes its own diagnostic session. The stored role determines permissions; a username containing `admin` does not grant administrator access.

For direct Flask/Python startup, existing shell variables take precedence over `.env`. If diagnostics still show sample mode after you edited `.env` to mysql/false, clear only the old preview variables from the current PowerShell session and retry:

~~~powershell
Remove-Item Env:DATA_BACKEND, Env:UI_PREVIEW -ErrorAction SilentlyContinue
& $projectPython -m flask --app run auth-check --username demo.admin
~~~

Public home, listing search, listing detail and Trip Planning now read the SAME MySQL catalogue. A new database has no listings, so an empty public page is expected. Published records created/imported by the team's listing-management work appear automatically; restarting Flask is unnecessary.

Tourists remain anonymous. A trip plan stores ordered IDs in its existing signed browser cookie. No trip_plans table is added. Withdrawn items remain removable. Draft/review edits are shown as unavailable without exposing their private content.

The other owners' listing-write, feedback-write and report routes in this uploaded snapshot are still UI placeholders. Their sample dashboard data and success flashes are not evidence of database writes. This change supplies their shared database and authentication interfaces; it does not complete those modules.

## 6. Run the tests

Portable tests:

~~~powershell
& $projectPython -m unittest discover -s tests -v
~~~

Expected: 47 passed, 34 explicitly skipped because no live test server was requested.

For all 81 tests, use a LOCAL test-server account with permission to create/drop databases. The test suite creates a randomly named sarawak_test_<uuid> database and removes only that newly created database.

~~~powershell
$env:RUN_MYSQL_TESTS = "1"
$env:MYSQL_TEST_HOST = "127.0.0.1"
$env:MYSQL_TEST_PORT = "3306"
$env:MYSQL_TEST_USER = "root"
$testPassword = Read-Host "Local MySQL test account password" -AsSecureString
$env:MYSQL_TEST_PASSWORD = [System.Net.NetworkCredential]::new("", $testPassword).Password
& $projectPython -m unittest discover -s tests -v
Remove-Item Env:MYSQL_TEST_PASSWORD
Remove-Item Env:RUN_MYSQL_TESTS
~~~

Use your own test-account name if it is not root. The application user restricted to sarawak_tourism.* cannot create the isolated test database. Tests use the isolated test database; the launcher test explicitly supplies its test settings. See ../testing/STAFF_LOGIN_FIX_RESULTS.md for the latest execution evidence.

## 7. Optional UI-only preview

For visual work on public pages, use `start-preview.bat` or `start.bat --preview`. Alternatively, explicitly set DATA_BACKEND=sample and UI_PREVIEW=true before direct Python startup. Staff preview authentication is removed in every mode. In sample mode the staff login page returns 503 with a clear unavailable message and no password form. Old preview-role cookies are discarded, and POST /staff/preview-login returns 404.

Switch back to DATA_BACKEND=mysql and UI_PREVIEW=false for integration and submission.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Missing FLASK_SECRET_KEY | Generate a key and save it in .env. |
| Access denied or db-check fails | Check the server, port, database name and account permissions locally. |
| init-db says database not empty | Keep existing data; use db-check and compare with the supplied schema. |
| Public listings are empty | Check for records with exact status Published. The app does not insert sample data. |
| Staff login fails | Use the created username; check active status or reset the password locally. |
| Login still shows old preview buttons | Stop the old server, run from the integrated repository root, and use the updated files. The current login template has no preview buttons. |
| Staff sign-in is unavailable in this preview | Use normal start.bat with MySQL configured; do not use start-preview.bat to test authentication. |
| CLI credentials work but browser login does not | Compare application/database settings, use the same host throughout, and verify SESSION_COOKIE_SECURE=false for local HTTP. Run the updated server on an unused port if an old process is still listening. |
| POST returns 400 | Reload the page to obtain a fresh form token. |
| Database unavailable page (503) | Run db-check. Database errors do not fall back to sample listings. |
| Plan disappears after key change | Restore the original FLASK_SECRET_KEY; old signed cookies need that key. |

For macOS/Linux, run `.venv/bin/python` directly in place of `& $projectPython` in the commands above.
