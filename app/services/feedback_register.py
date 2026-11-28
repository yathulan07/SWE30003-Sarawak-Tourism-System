"""Persist feedback and coordinate its locked review-status transitions."""

from datetime import datetime

from ..domain.feedback import Feedback


_SELECT_FEEDBACK = (
    "SELECT feedback_id, listing_id, message, contact_email, status, "
    "handled_by, handled_at, review_notes, created_at, updated_at FROM feedback"
)


class FeedbackNotFoundError(LookupError):
    """Raised when an operation targets feedback that does not exist."""


def _valid_id(value):
    """Return whether value is an unsigned MySQL feedback identifier."""
    return type(value) is int and 0 < value <= 4294967295


class FeedbackRegister:
    """Own MySQL reads, inserts, and transactional feedback updates."""

    def __init__(self, database):
        """Create a feedback register backed by the shared Database boundary."""
        self.database = database

    def submit(self, listing_id, message, email):
        """Validate and insert a visitor feedback message."""
        content = Feedback.clean_content({"message": message, "email": email})
        with self.database.transaction() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO feedback (listing_id, message, contact_email) "
                    "VALUES (%s, %s, %s)",
                    (listing_id, content["message"], content["contact_email"]),
                )
                return cursor.lastrowid

    def list(self, status=None):
        """Return feedback rows, optionally filtered by canonical status."""
        query = _SELECT_FEEDBACK
        params = ()
        if status is not None:
            query += " WHERE status = %s"
            params = (status,)
        query += " ORDER BY created_at DESC, feedback_id DESC"
        rows = self.database.fetch_all(query, params)
        return [Feedback.from_row(row) for row in rows]

    def find(self, feedback_id):
        """Return one feedback value or None when its ID does not exist."""
        if not _valid_id(feedback_id):
            return None
        row = self.database.fetch_one(
            _SELECT_FEEDBACK + " WHERE feedback_id = %s",
            (feedback_id,),
        )
        return Feedback.from_row(row) if row is not None else None

    def save_status(self, feedback_id, staff_id, new_status):
        """Lock feedback, validate its transition, and update review metadata."""
        if not _valid_id(feedback_id):
            raise FeedbackNotFoundError("Feedback not found.")

        with self.database.transaction() as connection:
            with connection.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute(
                    _SELECT_FEEDBACK + " WHERE feedback_id = %s FOR UPDATE",
                    (feedback_id,),
                )
                row = cursor.fetchone()
                if row is None:
                    raise FeedbackNotFoundError("Feedback not found.")

                changes = Feedback.from_row(row).changes_for_status(
                    new_status, staff_id)
                cursor.execute(
                    "UPDATE feedback SET status = %s, handled_by = %s, "
                    "handled_at = %s WHERE feedback_id = %s",
                    (
                        changes["status"],
                        changes["handled_by"],
                        changes["handled_at"],
                        feedback_id,
                    ),
                )
                return feedback_id


class PreviewFeedbackRegister:
    """Keep feedback interactions functional in the isolated UI preview."""

    _UI_TO_DATABASE_STATUS = {
        "new": "New",
        "reviewed": "Reviewed",
        "addressed": "Addressed",
    }
    _DATABASE_TO_UI_STATUS = {
        database_status: ui_status
        for ui_status, database_status in _UI_TO_DATABASE_STATUS.items()
    }

    def __init__(self, data):
        """Create an independent in-memory copy of preview feedback."""
        self.data = data
        self._rows = [dict(row) for row in data.FEEDBACK]

    def submit(self, listing_id, message, email):
        """Validate and add a feedback message to this preview instance."""
        content = Feedback.clean_content({"message": message, "email": email})
        now = datetime.now()
        feedback_id = max((row["id"] for row in self._rows), default=0) + 1
        self._rows.append({
            "id": feedback_id,
            "listing_id": listing_id,
            "message": content["message"],
            "email": content["contact_email"] or "",
            "submitted": now.strftime("%d %b %Y"),
            "status": "new",
            "handled_by": None,
            "handled_at": None,
        })
        return feedback_id

    def list(self, status=None):
        """Return preview feedback values, optionally filtered by status."""
        rows = []
        for row in self._rows:
            database_status = self._UI_TO_DATABASE_STATUS[row["status"]]
            if status is not None and database_status != status:
                continue
            rows.append(self._from_preview_row(row))
        return sorted(
            rows,
            key=lambda feedback: (
                feedback.created_at or datetime.min, feedback.feedback_id),
            reverse=True,
        )

    def find(self, feedback_id):
        """Return one preview feedback value or None when not found."""
        row = next(
            (item for item in self._rows if item["id"] == feedback_id), None)
        return self._from_preview_row(row) if row is not None else None

    def save_status(self, feedback_id, staff_id, new_status):
        """Apply the same sequential status rules to preview feedback."""
        row = next(
            (item for item in self._rows if item["id"] == feedback_id), None)
        if row is None:
            raise FeedbackNotFoundError("Feedback not found.")
        changes = self._from_preview_row(row).changes_for_status(
            new_status, staff_id)
        row.update(
            status=self._DATABASE_TO_UI_STATUS[changes["status"]],
            handled_by=changes["handled_by"],
            handled_at=changes["handled_at"],
        )
        return feedback_id

    @classmethod
    def _from_preview_row(cls, row):
        """Translate one sample record to the canonical feedback row shape."""
        return Feedback.from_row({
            "feedback_id": row["id"],
            "listing_id": row["listing_id"],
            "message": row["message"],
            "contact_email": row.get("email") or None,
            "status": cls._UI_TO_DATABASE_STATUS[row["status"]],
            "handled_by": row.get("handled_by"),
            "handled_at": row.get("handled_at"),
            "created_at": datetime.strptime(row["submitted"], "%d %b %Y"),
            "updated_at": row.get("handled_at"),
        })
