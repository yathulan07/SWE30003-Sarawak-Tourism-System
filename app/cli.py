"""Explicit database setup and staff-account operator commands."""
from pathlib import Path

import click
from flask import current_app

from .database import DatabaseError

TABLES = {"staff_accounts", "staff_sessions", "service_providers",
          "tourism_listings", "listing_images", "feedback"}


def initialize_database(database, schema_path):
    """Refuse non-empty schemas: MySQL DDL cannot be rolled back as a unit."""
    rows = database.fetch_all(
        "SELECT TABLE_NAME AS name FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA = DATABASE()")
    if rows:
        raise ValueError("Database is not empty. init-db will not overwrite existing tables.")
    sql = Path(schema_path).read_text(encoding="utf-8")
    sql = "\n".join(line for line in sql.splitlines() if not line.lstrip().startswith("--"))
    with database.transaction() as connection:
        with connection.cursor() as cursor:
            for statement in sql.split(";"):
                if statement.strip():
                    cursor.execute(statement)


def register_commands(app):
    def database():
        if app.config["DATA_BACKEND"] != "mysql":
            raise click.ClickException("This command requires DATA_BACKEND=mysql.")
        return current_app.extensions["database"]

    def run(operation):
        try:
            return operation()
        except (ValueError, DatabaseError) as exc:
            raise click.ClickException(str(exc)) from exc

    @app.cli.command("init-db")
    def init_db():
        """Import v0.1 into an existing EMPTY database. No DROP or seed data."""
        db = database()
        path = Path(app.root_path).parent / "sql" / "sarawak_tourism_schema_v0_1.sql"
        run(lambda: initialize_database(db, path))
        click.echo("Created all six tables. No accounts or listings were inserted.")

    @app.cli.command("db-check")
    def db_check():
        """Check connectivity, MySQL session settings and required tables."""
        db = database()
        info = run(lambda: db.fetch_one(
            "SELECT VERSION() AS version, DATABASE() AS db, "
            "@@session.time_zone AS timezone, @@session.sql_mode AS sql_mode"))
        rows = run(lambda: db.fetch_all(
            "SELECT TABLE_NAME AS name FROM information_schema.TABLES "
            "WHERE TABLE_SCHEMA = DATABASE()"))
        missing = TABLES - {row["name"] for row in rows}
        if missing:
            raise click.ClickException("Missing tables: " + ", ".join(sorted(missing)))
        click.echo(f"MySQL {info['version']}; database {info['db']}; timezone {info['timezone']}")
        click.echo(f"SQL mode: {info['sql_mode']}")
        click.echo("All six required tables found.")

    @app.cli.command("create-staff")
    @click.option("--username", required=True)
    @click.option("--name", "full_name", required=True)
    @click.option("--role", type=click.Choice(["ManagementUser", "Administrator"]),
                  default="ManagementUser", show_default=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_staff(username, full_name, role, password):
        """Create an account; prefer the hidden prompt to a password argument."""
        database()
        identifier = run(lambda: app.extensions["session_manager"].create_account(
            username, full_name, password, role))
        click.echo(f"Created staff account #{identifier}.")

    @app.cli.command("reset-staff-password")
    @click.option("--username", required=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def reset_password(username, password):
        """Reset a password and revoke all of that account's sessions."""
        database()
        run(lambda: app.extensions["session_manager"].update_credentials(username, password=password))
        click.echo("Password changed; all account sessions revoked.")

    @app.cli.command("set-staff-active")
    @click.option("--username", required=True)
    @click.option("--active/--inactive", default=False)
    def set_active(username, active):
        """Activate/deactivate a staff account and revoke its sessions."""
        database()
        run(lambda: app.extensions["session_manager"].update_credentials(username, is_active=active))
        click.echo("Account status changed; all account sessions revoked.")
