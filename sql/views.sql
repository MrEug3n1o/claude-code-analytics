-- Analytical views consumed by AnalyticsService (not by Streamlit directly).

CREATE OR REPLACE VIEW v_user_enrichment AS
SELECT
    e.email,
    e.full_name,
    e.practice,
    e.level,
    e.location
FROM employees e;

CREATE OR REPLACE VIEW v_sessions AS
SELECT
    ev.session_id,
    ev.user_email,
    u.full_name,
    u.practice,
    u.level,
    u.location,
    MIN(ev.event_timestamp) AS session_start,
    MAX(ev.event_timestamp) AS session_end,
    DATE_DIFF('second', MIN(ev.event_timestamp), MAX(ev.event_timestamp)) AS duration_seconds,
    COUNT(*) AS event_count,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.user_prompt') AS prompt_count,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.api_request') AS api_request_count,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_decision') AS tool_decision_count,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_result') AS tool_result_count,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.api_error') AS api_error_count,
    COALESCE(SUM(ev.cost_usd), 0) AS total_cost_usd,
    COALESCE(SUM(ev.input_tokens), 0) AS input_tokens,
    COALESCE(SUM(ev.output_tokens), 0) AS output_tokens,
    COALESCE(SUM(ev.cache_read_tokens), 0) AS cache_read_tokens,
    COALESCE(SUM(ev.cache_creation_tokens), 0) AS cache_creation_tokens
FROM events ev
LEFT JOIN v_user_enrichment u ON ev.user_email = u.email
GROUP BY
    ev.session_id,
    ev.user_email,
    u.full_name,
    u.practice,
    u.level,
    u.location;

CREATE OR REPLACE VIEW v_daily_usage AS
SELECT
    CAST(ev.event_timestamp AS DATE) AS usage_date,
    u.practice,
    u.level,
    COUNT(DISTINCT ev.user_email) AS active_users,
    COUNT(DISTINCT ev.session_id) AS session_count,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.api_request') AS api_requests,
    COALESCE(SUM(ev.cost_usd), 0) AS total_cost_usd,
    COALESCE(SUM(ev.input_tokens), 0) AS input_tokens,
    COALESCE(SUM(ev.output_tokens), 0) AS output_tokens,
    COALESCE(SUM(ev.cache_read_tokens), 0) AS cache_read_tokens,
    COALESCE(SUM(ev.cache_creation_tokens), 0) AS cache_creation_tokens,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.api_error') AS api_errors
FROM events ev
LEFT JOIN v_user_enrichment u ON ev.user_email = u.email
GROUP BY 1, 2, 3;

CREATE OR REPLACE VIEW v_model_stats AS
SELECT
    ev.model,
    u.practice,
    u.level,
    COUNT(*) AS request_count,
    COALESCE(SUM(ev.cost_usd), 0) AS total_cost_usd,
    COALESCE(AVG(ev.cost_usd), 0) AS avg_cost_usd,
    COALESCE(AVG(ev.duration_ms), 0) AS avg_duration_ms,
    COALESCE(SUM(ev.input_tokens), 0) AS input_tokens,
    COALESCE(SUM(ev.output_tokens), 0) AS output_tokens,
    COALESCE(SUM(ev.cache_read_tokens), 0) AS cache_read_tokens,
    COALESCE(SUM(ev.cache_creation_tokens), 0) AS cache_creation_tokens
FROM events ev
LEFT JOIN v_user_enrichment u ON ev.user_email = u.email
WHERE ev.event_type = 'claude_code.api_request'
  AND ev.model IS NOT NULL
GROUP BY 1, 2, 3;

CREATE OR REPLACE VIEW v_tool_stats AS
SELECT
    COALESCE(ev.tool_name, 'unknown') AS tool_name,
    u.practice,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_decision') AS decisions,
    COUNT(*) FILTER (
        WHERE ev.event_type = 'claude_code.tool_decision' AND ev.decision = 'accept'
    ) AS accepts,
    COUNT(*) FILTER (
        WHERE ev.event_type = 'claude_code.tool_decision' AND ev.decision = 'reject'
    ) AS rejects,
    COUNT(*) FILTER (WHERE ev.event_type = 'claude_code.tool_result') AS results,
    COUNT(*) FILTER (
        WHERE ev.event_type = 'claude_code.tool_result' AND ev.success = TRUE
    ) AS successes,
    COALESCE(AVG(ev.duration_ms) FILTER (
        WHERE ev.event_type = 'claude_code.tool_result'
    ), 0) AS avg_result_duration_ms
FROM events ev
LEFT JOIN v_user_enrichment u ON ev.user_email = u.email
WHERE ev.event_type IN ('claude_code.tool_decision', 'claude_code.tool_result')
GROUP BY 1, 2;

CREATE OR REPLACE VIEW v_error_stats AS
SELECT
    COALESCE(ev.model, 'unknown') AS model,
    COALESCE(ev.error_message, 'unknown') AS error_message,
    COALESCE(ev.status_code, 'unknown') AS status_code,
    u.practice,
    COUNT(*) AS error_count,
    COALESCE(AVG(ev.duration_ms), 0) AS avg_duration_ms,
    COALESCE(AVG(ev.attempt), 0) AS avg_attempt
FROM events ev
LEFT JOIN v_user_enrichment u ON ev.user_email = u.email
WHERE ev.event_type = 'claude_code.api_error'
GROUP BY 1, 2, 3, 4;
