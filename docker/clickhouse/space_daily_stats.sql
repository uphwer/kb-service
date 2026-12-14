CREATE TABLE IF NOT EXISTS space_daily_stats
(
    space_id UInt64,
    day Date,
    pages_count UInt64,
    published_count UInt64,
    comments_count UInt64,
    loaded_at DateTime64(6, 'UTC') DEFAULT now64(6)
)
ENGINE = ReplacingMergeTree(loaded_at)
ORDER BY (space_id, day);
