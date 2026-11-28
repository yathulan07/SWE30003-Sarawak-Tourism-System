"""Construct and register the application's shared service collaborators."""

from ..controllers.user_controller import UserController
from ..database import Database
from ..services.listing import Listing
from ..services.listing_catalogue import ListingCatalogue
from ..services.feedback_register import (
    FeedbackRegister,
    PreviewFeedbackRegister,
)
from ..services.listing_data import (
    PreviewListingCatalogue,
    PublicListingData,
)
from ..services.session_manager import SessionManager
from ..services.statistics import Statistics


class TourismSystem:
    """Own and register application-wide database and service instances."""

    def __init__(self, app):
        """Initialize system state and start the configured backend."""
        self.app = app
        self.database = None
        self.catalogue = None
        self.listing = None
        self.user_controller = None
        self.feedback_register = None
        self.statistics = None
        self.sessions = None
        self.start()

    def start(self):
        """Create collaborators in dependency order and register extensions."""
        if self.app.config["DATA_BACKEND"] == "mysql":
            self.database = Database(self.app.config)
            self.catalogue = ListingCatalogue(self.database)
            self.feedback_register = FeedbackRegister(self.database)
        else:
            from .. import sample_data

            self.catalogue = PreviewListingCatalogue(sample_data)
            self.feedback_register = PreviewFeedbackRegister(sample_data)

        self.listing = Listing(self.catalogue)
        self.listing_data = PublicListingData(self.catalogue)
        self.statistics = Statistics(self.catalogue, self.feedback_register)
        self.user_controller = UserController(
            self.catalogue, self.listing, self.listing_data,
            self.app.extensions, self.feedback_register, self.statistics)

        if self.app.config["DATA_BACKEND"] == "mysql":
            self.sessions = SessionManager(
                self.database, self.app.config["STAFF_SESSION_MINUTES"])

        self.app.extensions.update(
            listing_catalogue=self.catalogue,
            listing_data=self.listing_data,
            feedback_register=self.feedback_register,
            statistics=self.statistics,
            user_controller=self.user_controller,
            trip_plan_listing_lookup=self.catalogue.get_plan_listing)
        if self.database is not None:
            self.app.extensions.update(
                database=self.database,
                session_manager=self.sessions)
        self.app.extensions["tourism_system"] = self
        return self
