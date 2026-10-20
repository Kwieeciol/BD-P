-- depends: 007_functions

INSERT INTO rating_categories (name) VALUES
('sos'), ('mięso'), ('porcja'), ('czystość'), ('przeżywalność')
ON CONFLICT (name) DO NOTHING;
