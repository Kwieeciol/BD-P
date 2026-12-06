-- depends: 023_admin_remove_venue_owner

CREATE INDEX idx_venues_city_id ON venues (city_id);
CREATE INDEX idx_reviews_venue_id ON reviews (venue_id);
CREATE INDEX idx_menu_items_venue_id ON menu_items (venue_id);
CREATE INDEX idx_venue_owners_venue_id ON venue_owners (venue_id);
CREATE INDEX idx_reports_status ON reports (status);
