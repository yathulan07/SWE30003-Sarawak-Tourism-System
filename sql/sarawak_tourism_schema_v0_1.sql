-- Sarawak Tourism Online System - shared schema v0.1
-- Initial integration draft, 15 November 2026. SQL target: MySQL 8.4.
-- Run once in an EMPTY database selected by the caller, e.g. sarawak_tourism.
-- No DROP statements and no default credentials are included.
-- Every application connection must use UTC and a strict SQL mode.
-- Changes after this baseline should be separate numbered migrations.
SET NAMES utf8mb4;
SET time_zone = '+00:00';

CREATE TABLE staff_accounts (
  staff_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  username VARCHAR(50) NOT NULL,
  full_name VARCHAR(100) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) COLLATE utf8mb4_bin NOT NULL DEFAULT 'ManagementUser',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (staff_id),
  CONSTRAINT uq_staff_username UNIQUE (username),
  CONSTRAINT ck_staff_username_length CHECK (CHAR_LENGTH(TRIM(username)) BETWEEN 3 AND 50),
  CONSTRAINT ck_staff_name CHECK (CHAR_LENGTH(TRIM(full_name)) > 0),
  CONSTRAINT ck_staff_password_hash CHECK (CHAR_LENGTH(password_hash) > 0),
  CONSTRAINT ck_staff_role CHECK (role IN ('ManagementUser', 'Administrator')),
  CONSTRAINT ck_staff_active CHECK (is_active IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE staff_sessions (
  session_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  staff_id INT UNSIGNED NOT NULL,
  token_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  last_seen_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  expires_at DATETIME NOT NULL,
  PRIMARY KEY (session_id),
  CONSTRAINT uq_session_token_hash UNIQUE (token_hash),
  INDEX ix_sessions_staff (staff_id),
  INDEX ix_sessions_expiry (expires_at),
  CONSTRAINT fk_staff_sessions_staff_id FOREIGN KEY (staff_id)
    REFERENCES staff_accounts (staff_id)
    ON DELETE CASCADE ON UPDATE RESTRICT,
  CONSTRAINT ck_session_times CHECK (expires_at > created_at AND last_seen_at >= created_at AND last_seen_at < expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE service_providers (
  provider_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name VARCHAR(150) NOT NULL,
  contact_phone VARCHAR(30) NULL DEFAULT NULL,
  contact_email VARCHAR(254) NULL DEFAULT NULL,
  website_url VARCHAR(2048) NULL DEFAULT NULL,
  address VARCHAR(255) NULL DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (provider_id),
  CONSTRAINT ck_provider_name CHECK (CHAR_LENGTH(TRIM(name)) > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE tourism_listings (
  listing_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  provider_id INT UNSIGNED NULL DEFAULT NULL,
  title VARCHAR(150) NOT NULL,
  description TEXT NULL DEFAULT NULL,
  category VARCHAR(20) COLLATE utf8mb4_bin NOT NULL,
  location VARCHAR(100) NOT NULL,
  address VARCHAR(255) NULL DEFAULT NULL,
  price_info VARCHAR(255) NULL DEFAULT NULL,
  opening_hours VARCHAR(255) NULL DEFAULT NULL,
  contact_phone VARCHAR(30) NULL DEFAULT NULL,
  contact_email VARCHAR(254) NULL DEFAULT NULL,
  facilities VARCHAR(1000) NULL DEFAULT NULL,
  booking_url VARCHAR(2048) NULL DEFAULT NULL,
  status VARCHAR(20) COLLATE utf8mb4_bin NOT NULL DEFAULT 'Draft',
  created_by INT UNSIGNED NOT NULL,
  last_edited_by INT UNSIGNED NOT NULL,
  reviewed_by INT UNSIGNED NULL DEFAULT NULL,
  reviewed_at DATETIME NULL DEFAULT NULL,
  published_at DATETIME NULL DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (listing_id),
  INDEX ix_listings_public_search (status, category, location),
  INDEX ix_listings_provider (provider_id),
  INDEX ix_listings_creator (created_by),
  INDEX ix_listings_editor (last_edited_by),
  INDEX ix_listings_reviewer (reviewed_by),
  CONSTRAINT fk_tourism_listings_provider_id FOREIGN KEY (provider_id)
    REFERENCES service_providers (provider_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_tourism_listings_created_by FOREIGN KEY (created_by)
    REFERENCES staff_accounts (staff_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_tourism_listings_last_edited_by FOREIGN KEY (last_edited_by)
    REFERENCES staff_accounts (staff_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_tourism_listings_reviewed_by FOREIGN KEY (reviewed_by)
    REFERENCES staff_accounts (staff_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT ck_listing_title CHECK (CHAR_LENGTH(TRIM(title)) > 0),
  CONSTRAINT ck_listing_location CHECK (CHAR_LENGTH(TRIM(location)) > 0),
  CONSTRAINT ck_listing_description_length CHECK (description IS NULL OR CHAR_LENGTH(description) <= 5000),
  CONSTRAINT ck_listing_category CHECK (category IN ('Attraction', 'Accommodation', 'Restaurant', 'Transport', 'Activity', 'Event')),
  CONSTRAINT ck_listing_status CHECK (status IN ('Draft', 'Pending Review', 'Published', 'Withdrawn'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE listing_images (
  image_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  listing_id INT UNSIGNED NOT NULL,
  file_path VARCHAR(500) NOT NULL,
  alt_text VARCHAR(150) NULL DEFAULT NULL,
  sort_order SMALLINT UNSIGNED NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (image_id),
  CONSTRAINT uq_listing_image_order UNIQUE (listing_id, sort_order),
  CONSTRAINT fk_listing_images_listing_id FOREIGN KEY (listing_id)
    REFERENCES tourism_listings (listing_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT ck_image_path CHECK (CHAR_LENGTH(TRIM(file_path)) > 0),
  CONSTRAINT ck_image_order CHECK (sort_order >= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE feedback (
  feedback_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  listing_id INT UNSIGNED NOT NULL,
  message VARCHAR(2000) NOT NULL,
  contact_email VARCHAR(254) NULL DEFAULT NULL,
  status VARCHAR(10) COLLATE utf8mb4_bin NOT NULL DEFAULT 'New',
  handled_by INT UNSIGNED NULL DEFAULT NULL,
  handled_at DATETIME NULL DEFAULT NULL,
  review_notes VARCHAR(1000) NULL DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (feedback_id),
  INDEX ix_feedback_listing (listing_id),
  INDEX ix_feedback_status (status, created_at),
  INDEX ix_feedback_handler (handled_by),
  CONSTRAINT fk_feedback_listing_id FOREIGN KEY (listing_id)
    REFERENCES tourism_listings (listing_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_feedback_handled_by FOREIGN KEY (handled_by)
    REFERENCES staff_accounts (staff_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT ck_feedback_message CHECK (CHAR_LENGTH(TRIM(message)) > 0),
  CONSTRAINT ck_feedback_status CHECK (status IN ('New', 'Reviewed', 'Addressed'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- APPLICATION RULES (not enforced by the DDL above):
-- SessionManager checks is_active, current role and expires_at on every staff request.
-- After each accepted request, update last_seen_at and extend expires_at by the configured idle timeout.
-- Username validation: lowercase ASCII letters, digits, underscore, dot or hyphen; 3-50 characters.
-- Generate password hashes in the application. Do not use SHA-256 for passwords.
-- The raw session token is a cryptographically random secret; only its SHA-256 hash is stored.
-- Logout deletes the session row. Account deactivation or password changes remove its sessions.
-- All public listing queries require status = Published.
-- Publication requires Pending Review, required content, and a reviewer different from
-- created_by and last_edited_by. Check and update within one transaction.
-- Content edits return the listing to Draft and clear reviewed_by, reviewed_at, published_at.
-- Withdraw listings instead of deleting them. Keep feedback linked to the original listing.
-- Feedback transitions: New -> Reviewed -> Addressed; set handled_by and handled_at.
-- TripPlan is device-local: one ordered list of at most 50 distinct listing IDs.
-- Statistics are calculated from tourism_listings and feedback; no statistics table.
