-- PostgreSQL Schema for HackerRank Orchestrate December 2026

CREATE TABLE IF NOT EXISTS campaign_briefs (
    campaign_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    content TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS marketing_requests (
    case_id TEXT PRIMARY KEY,
    campaign_id TEXT NOT NULL,
    question TEXT NOT NULL,
    as_of DATE NOT NULL,
    decision_deadline DATE,
    budget_usd DOUBLE PRECISION NOT NULL,
    objective TEXT NOT NULL,
    success_event TEXT,
    outcome_value_usd DOUBLE PRECISION,
    incentive_cost_usd DOUBLE PRECISION,
    secondary_metric TEXT,
    secondary_operator TEXT,
    secondary_limit_pct DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS ads (
    ad_id TEXT PRIMARY KEY,
    campaign_id TEXT,
    ad_copy TEXT,
    cta TEXT,
    media_path TEXT,
    ad_source TEXT,
    brand TEXT
);

CREATE TABLE IF NOT EXISTS case_scopes (
    scope_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    country TEXT,
    region TEXT,
    audience TEXT,
    platform TEXT,
    channel TEXT,
    device TEXT,
    os TEXT,
    language TEXT,
    age_band TEXT,
    eligible INTEGER,
    max_spend_usd DOUBLE PRECISION
);

CREATE TABLE IF NOT EXISTS ad_limits (
    limit_id TEXT PRIMARY KEY,
    scope_id TEXT NOT NULL,
    ad_id TEXT NOT NULL,
    max_spend_usd DOUBLE PRECISION,
    remaining_capacity INTEGER,
    effective_on DATE,
    reported_on DATE,
    reason TEXT
);

CREATE TABLE IF NOT EXISTS delivery_report (
    delivery_id TEXT PRIMARY KEY,
    scope_id TEXT NOT NULL,
    delivery_date DATE,
    impressions INTEGER,
    clicks INTEGER,
    interactions INTEGER,
    video_starts INTEGER,
    spend_usd DOUBLE PRECISION,
    ad_id TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS outcome_reports (
    report_id TEXT PRIMARY KEY,
    delivery_id TEXT NOT NULL,
    event TEXT,
    stage TEXT,
    count INTEGER,
    reported_on DATE,
    settles_on DATE,
    measurement_definition TEXT
);

CREATE TABLE IF NOT EXISTS secondary_reports (
    report_id TEXT PRIMARY KEY,
    delivery_id TEXT NOT NULL,
    metric TEXT,
    numerator INTEGER,
    denominator INTEGER,
    window_days INTEGER,
    reported_on DATE,
    settles_on DATE
);

CREATE TABLE IF NOT EXISTS ab_tests (
    comparison_id TEXT NOT NULL,
    arm_id TEXT NOT NULL,
    delivery_id TEXT NOT NULL,
    assignment_method TEXT,
    changed_element TEXT,
    held_fixed TEXT,
    reported_on DATE,
    PRIMARY KEY (comparison_id, arm_id, delivery_id)
);

CREATE TABLE IF NOT EXISTS video_segment_metrics (
    segment_report_id TEXT PRIMARY KEY,
    delivery_id TEXT NOT NULL,
    segment_start_ms INTEGER,
    segment_end_ms INTEGER,
    playbacks_at_start INTEGER,
    playbacks_at_end INTEGER,
    cta_clicks INTEGER,
    reported_on DATE
);

-- Indexes for fast as_of cutoff and scope/ad/delivery joins
CREATE INDEX IF NOT EXISTS idx_marketing_requests_campaign ON marketing_requests(campaign_id);
CREATE INDEX IF NOT EXISTS idx_case_scopes_case ON case_scopes(case_id);
CREATE INDEX IF NOT EXISTS idx_ad_limits_scope_ad ON ad_limits(scope_id, ad_id);
CREATE INDEX IF NOT EXISTS idx_delivery_scope ON delivery_report(scope_id);
CREATE INDEX IF NOT EXISTS idx_delivery_ad ON delivery_report(ad_id);
CREATE INDEX IF NOT EXISTS idx_delivery_date ON delivery_report(delivery_date);
CREATE INDEX IF NOT EXISTS idx_outcome_delivery ON outcome_reports(delivery_id);
CREATE INDEX IF NOT EXISTS idx_outcome_reported ON outcome_reports(reported_on);
CREATE INDEX IF NOT EXISTS idx_secondary_delivery ON secondary_reports(delivery_id);
CREATE INDEX IF NOT EXISTS idx_secondary_reported ON secondary_reports(reported_on);
CREATE INDEX IF NOT EXISTS idx_ab_tests_delivery ON ab_tests(delivery_id);
CREATE INDEX IF NOT EXISTS idx_video_seg_delivery ON video_segment_metrics(delivery_id);
