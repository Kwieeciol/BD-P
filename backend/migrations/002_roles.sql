-- depends: 001_init_tables

INSERT INTO roles (name) VALUES
('user'),
('owner'),
('admin')
ON CONFLICT (name) DO NOTHING;
