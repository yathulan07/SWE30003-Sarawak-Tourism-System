"""Construct shared database, catalogue and authentication collaborators."""
from .. import sample_data
from ..database import Database
from ..services.listing_catalogue import ListingCatalogue
from ..services.listing_data import PublicListingData
from ..services.session_manager import SessionManager


class TourismSystem:
    def __init__(self, app):
        self.database = None
        self.catalogue = None
        self.sessions = None
        if app.config["DATA_BACKEND"] == "mysql":
            self.database = Database(app.config)
            self.catalogue = ListingCatalogue(self.database)
            self.sessions = SessionManager(
                self.database, app.config["STAFF_SESSION_MINUTES"])
            app.extensions.update(
                database=self.database, listing_catalogue=self.catalogue,
                session_manager=self.sessions,
                listing_data=PublicListingData(self.catalogue),
                trip_plan_listing_lookup=self.catalogue.get_plan_listing)
        else:
            app.extensions["listing_data"] = sample_data
        app.extensions["tourism_system"] = self
