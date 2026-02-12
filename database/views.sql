-- Views for Power BI

-- 1. Average Rating per Movie
CREATE OR REPLACE VIEW vw_movie_analytics AS
SELECT 
    m.movie_id,
    m.title,
    m.genres,
    COUNT(r.rating) as rating_count,
    AVG(r.rating) as avg_rating
FROM movies m
JOIN ratings r ON m.movie_id = r.movie_id
GROUP BY m.movie_id, m.title, m.genres;

-- 2. User Activity Summary (no demographic info in this dataset)
CREATE OR REPLACE VIEW vw_user_activity AS
SELECT 
    r.user_id,
    COUNT(r.rating) as total_ratings,
    AVG(r.rating) as avg_user_rating
FROM ratings r
GROUP BY r.user_id;

-- 3. Top Rated Movies (with minimum 10 ratings)
CREATE OR REPLACE VIEW vw_top_movies AS
SELECT * FROM vw_movie_analytics
WHERE rating_count >= 10
ORDER BY avg_rating DESC;

-- 4. Genres Popularity
-- Note: Genres are pipe-separated string in this dataset, string splitting logic is complex in standard SQL without functions,
-- simpler to do in Power BI Power Query, but here is a simple view of raw data
CREATE OR REPLACE VIEW vw_ratings_full AS
SELECT 
    r.rating_id,
    r.user_id,
    r.movie_id,
    m.title,
    m.genres,
    r.rating,
    r.timestamp
FROM ratings r
JOIN movies m ON r.movie_id = m.movie_id;
