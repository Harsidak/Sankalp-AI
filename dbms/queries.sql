-- The reporting queries behind the web app's dashboard and insights pages, written as plain SQL.
-- Load the demo data first (cd web/backend && python -m app.scripts.seed), then:
--   mysql -u root -p --table < dbms/queries.sql

USE sankalp;

SET @user_id = (SELECT id FROM users WHERE email = 'demo@sankalp.app');
SET @since = CURDATE() - INTERVAL 29 DAY;


-- 1. Mood and energy for every day of the last 30, NULL on days without a check-in.
--    A recursive CTE builds the calendar so that missing days still appear as rows.
WITH RECURSIVE calendar (day) AS (
    SELECT CAST(@since AS DATE)
    UNION ALL
    SELECT day + INTERVAL 1 DAY FROM calendar WHERE day < CURDATE()
)
SELECT calendar.day, c.mood_score, c.energy_score
FROM calendar
LEFT JOIN checkins c ON c.user_id = @user_id AND c.checkin_date = calendar.day
ORDER BY calendar.day;


-- 2. Averages over the same window.
SELECT COUNT(*)                     AS checkins,
       ROUND(AVG(mood_score), 2)   AS avg_mood,
       ROUND(AVG(energy_score), 2) AS avg_energy
FROM checkins
WHERE user_id = @user_id AND checkin_date >= @since;


-- 3. Check-in streaks. Consecutive dates minus their row number give the same value,
--    so each unbroken run of days collapses into one group ("gaps and islands").
WITH numbered AS (
    SELECT checkin_date,
           checkin_date - INTERVAL ROW_NUMBER() OVER (ORDER BY checkin_date) DAY AS run_id
    FROM checkins
    WHERE user_id = @user_id
)
SELECT MIN(checkin_date) AS started, MAX(checkin_date) AS ended, COUNT(*) AS days
FROM numbered
GROUP BY run_id
ORDER BY days DESC
LIMIT 5;


-- 4. How often each active habit was kept in the window. The LEFT JOIN keeps habits with zero logs.
SELECT h.name, h.target_per_week, COUNT(l.id) AS times_kept
FROM habits h
LEFT JOIN habit_logs l ON l.habit_id = h.id AND l.completed_date >= @since
WHERE h.user_id = @user_id AND NOT h.is_archived
GROUP BY h.id, h.name, h.target_per_week
ORDER BY times_kept DESC, h.name;


-- 5. Average mood on days each habit was kept versus missed.
--    Every habit is paired with every check-in day; the LEFT JOIN to habit_logs is NULL
--    exactly on the days the habit was missed. A habit counts from when tracking began.
SELECT h.name,
       COUNT(l.id)                                                      AS days_kept,
       COUNT(*) - COUNT(l.id)                                           AS days_missed,
       ROUND(AVG(CASE WHEN l.id IS NOT NULL THEN c.mood_score END), 2) AS mood_when_kept,
       ROUND(AVG(CASE WHEN l.id IS NULL THEN c.mood_score END), 2)     AS mood_when_missed,
       ROUND(AVG(CASE WHEN l.id IS NOT NULL THEN c.mood_score END)
           - AVG(CASE WHEN l.id IS NULL THEN c.mood_score END), 2)     AS difference
FROM habits h
JOIN checkins c ON c.user_id = h.user_id
LEFT JOIN habit_logs l ON l.habit_id = h.id AND l.completed_date = c.checkin_date
WHERE h.user_id = @user_id
  AND NOT h.is_archived
  AND c.checkin_date >= @since
  AND c.checkin_date >= LEAST(
        DATE(h.created_at),
        COALESCE((SELECT MIN(first.completed_date) FROM habit_logs first WHERE first.habit_id = h.id),
                 DATE(h.created_at)))
GROUP BY h.id, h.name
ORDER BY difference DESC;


-- 6. Mood by day of the week, Monday first.
SELECT DAYNAME(checkin_date)     AS weekday,
       COUNT(*)                  AS checkins,
       ROUND(AVG(mood_score), 2) AS avg_mood
FROM checkins
WHERE user_id = @user_id AND checkin_date >= @since
GROUP BY WEEKDAY(checkin_date), DAYNAME(checkin_date)
ORDER BY WEEKDAY(checkin_date);


-- 7. How many check-ins landed on each mood score, including scores that never occurred.
WITH RECURSIVE scores (score) AS (
    SELECT 1
    UNION ALL
    SELECT score + 1 FROM scores WHERE score < 5
)
SELECT scores.score, COUNT(c.id) AS checkins
FROM scores
LEFT JOIN checkins c ON c.mood_score = scores.score AND c.user_id = @user_id AND c.checkin_date >= @since
GROUP BY scores.score
ORDER BY scores.score;


-- 8. Average mood on the days each tag was written about. The LEFT JOIN keeps entries
--    written on days without a check-in: they count as entries but add nothing to the average.
SELECT t.name,
       COUNT(DISTINCT e.id)        AS entries,
       ROUND(AVG(c.mood_score), 2) AS avg_mood
FROM tags t
JOIN entry_tags et ON et.tag_id = t.id
JOIN journal_entries e ON e.id = et.entry_id
LEFT JOIN checkins c ON c.user_id = t.user_id AND c.checkin_date = DATE(e.created_at)
WHERE t.user_id = @user_id AND DATE(e.created_at) >= @since
GROUP BY t.id, t.name
ORDER BY entries DESC, t.name;


-- 9. Tags that are used together on the same entry: a self-join on the entry_tags join table.
SELECT a.name AS tag, b.name AS used_with, COUNT(*) AS entries
FROM entry_tags x
JOIN entry_tags y ON y.entry_id = x.entry_id AND y.tag_id > x.tag_id
JOIN tags a ON a.id = x.tag_id
JOIN tags b ON b.id = y.tag_id
WHERE a.user_id = @user_id
GROUP BY a.name, b.name
ORDER BY entries DESC, tag, used_with
LIMIT 5;


-- 10. Every row the account owns. Deleting the users row removes all of them through ON DELETE CASCADE.
SELECT 'checkins' AS table_name, COUNT(*) AS row_count FROM checkins WHERE user_id = @user_id
UNION ALL
SELECT 'journal_entries', COUNT(*) FROM journal_entries WHERE user_id = @user_id
UNION ALL
SELECT 'entry_tags', COUNT(*) FROM entry_tags et JOIN journal_entries e ON e.id = et.entry_id WHERE e.user_id = @user_id
UNION ALL
SELECT 'tags', COUNT(*) FROM tags WHERE user_id = @user_id
UNION ALL
SELECT 'habits', COUNT(*) FROM habits WHERE user_id = @user_id
UNION ALL
SELECT 'habit_logs', COUNT(*) FROM habit_logs l JOIN habits h ON h.id = l.habit_id WHERE h.user_id = @user_id
UNION ALL
SELECT 'refresh_tokens', COUNT(*) FROM refresh_tokens WHERE user_id = @user_id;
