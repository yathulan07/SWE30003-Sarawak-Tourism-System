"""TripPlan domain class from SWE30003 Assignment 2, refined for implementation.

One tourist plan holds an ordered list of distinct published-listing identifiers.
Its identifiers are stored on the visitor's browser as a signed Flask session cookie;
only the identifiers, NOT cached listing details, are saved. Details are refreshed
from the shared catalogue each time the plan is viewed.
"""


class TripPlanError(ValueError):
    """Invalid request to change the trip plan."""


class DuplicateListingError(TripPlanError):
    """The listing is already present in this plan."""


class PlanFullError(TripPlanError):
    """The plan has reached its listing limit."""


class MissingListingError(TripPlanError):
    """Cannot modify a listing not present in the plan."""


class TripPlan:
    """Manage an ordered collection of at most 50 distinct listing IDs.

    Collaborators: the tourist-facing controller and ListingCatalogue. The
    catalogue is responsible for up-to-date listing information and statuses.
    """

    MAX_LISTINGS = 50

    def __init__(self, listing_ids=None):
        self._listing_ids = []
        for listing_id in listing_ids if listing_ids is not None else []:
            self.add(listing_id)

    @staticmethod
    def _require_listing_id(listing_id):
        """Accept positive integer IDs; reject booleans and string IDs."""
        if type(listing_id) is not int or listing_id <= 0:
            raise TripPlanError("A listing ID must be a positive integer.")

    @property
    def listing_ids(self):
        """Return a copy, preventing outside code from bypassing validation."""
        return self._listing_ids.copy()

    def __len__(self):
        return len(self._listing_ids)

    def add(self, listing_id):
        self._require_listing_id(listing_id)
        if listing_id in self._listing_ids:
            raise DuplicateListingError("This listing is already in your trip plan.")
        if len(self._listing_ids) >= self.MAX_LISTINGS:
            raise PlanFullError("Your trip plan can contain no more than 50 listings.")
        self._listing_ids.append(listing_id)

    def remove(self, listing_id):
        self._require_listing_id(listing_id)
        try:
            self._listing_ids.remove(listing_id)
        except ValueError as exc:
            raise MissingListingError("This listing is not in your trip plan.") from exc

    def move(self, listing_id, direction):
        """Move one item up or down by one place. Return False at the edge."""
        self._require_listing_id(listing_id)
        if direction not in ("up", "down"):
            raise TripPlanError("Unsupported move direction.")
        if listing_id not in self._listing_ids:
            raise MissingListingError("This listing is not in your trip plan.")
        index = self._listing_ids.index(listing_id)
        new_index = index + (-1 if direction == "up" else 1)
        if not 0 <= new_index < len(self._listing_ids):
            return False
        self._listing_ids[index], self._listing_ids[new_index] = (
            self._listing_ids[new_index], self._listing_ids[index]
        )
        return True
