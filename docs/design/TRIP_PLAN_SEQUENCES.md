# Trip Planning — A3 sequence diagrams for the report

These diagrams describe the currently tested HTTP and domain logic. The `ListingCatalogue` lifeline is a **future integration target**, while `TripListingLookup` is the currently implemented adapter with sample-data fallback.

## Add listing

```mermaid
sequenceDiagram
    actor Tourist
    participant Browser
    participant Controller as Public Flask controller
    participant Lookup as TripListingLookup adapter
    participant Plan as TripPlan
    Tourist->>Browser: Click Add to trip plan
    Browser->>Controller: POST /listings/{id}/trip-plan (CSRF)
    Controller->>Controller: Validate CSRF
    Controller->>Lookup: get_listing_for_plan(id)
    Lookup-->>Controller: Current listing/status
    alt Not Published or not found
        Controller-->>Browser: Reject and show message
    else Published
        Controller->>Plan: Reconstruct from saved IDs
        Controller->>Plan: add(id)
        alt Duplicate or plan already full
            Plan-->>Controller: Domain error
            Controller-->>Browser: Validation message
        else Valid
            Plan-->>Controller: Updated IDs
            Controller->>Browser: Save signed permanent session cookie
            Controller-->>Browser: Redirect to /trip-plan + confirmation
        end
    end
```

## Remove, reorder, show withdrawal

```mermaid
sequenceDiagram
    actor Tourist
    participant Controller as Public Flask controller
    participant Plan as TripPlan
    participant Lookup as TripListingLookup adapter
    Tourist->>Controller: GET /trip-plan
    Controller->>Plan: Reconstruct stored IDs
    loop For each ID
        Controller->>Lookup: get_listing_for_plan(id)
        Lookup-->>Controller: Current status/details or missing
    end
    Controller-->>Tourist: Current ordered plan; withdrawn warning where needed
    Tourist->>Controller: POST /trip-plan/{id}/up, down or remove
    Controller->>Controller: Check CSRF
    Controller->>Plan: move(id,direction) or remove(id)
    Plan-->>Controller: Updated ordered IDs or error
    Controller-->>Tourist: Save cookie and show result
```

**For the final UML/sequence diagram**, use the team's agreed object names (especially `UserController` / `ListingCatalogue`) and accurately describe the Flask HTTP adapter. Do not pretend that the MySQL catalogue is already running.
