-- =============================================================================
-- M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation
-- PostgreSQL 16+ Database Schema (16 tables: 10 v1 + 6 v2 Active Learning)
-- Owner: agent-3 (Backend Dev & Integration Owner)
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- -----------------------------------------------------------------------------
-- Utility Trigger Function: auto-update updated_at timestamp
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- =============================================================================
-- 1. DATASETS (Core Entity #1)
-- =============================================================================
CREATE TABLE IF NOT EXISTS datasets (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(255) NOT NULL,
    description         TEXT,
    split               VARCHAR(32) NOT NULL DEFAULT 'train'
                        CHECK (split IN ('train', 'val', 'calibration', 'test', 'unassigned')),
    class_map           JSONB NOT NULL,
    storage_path        TEXT,
    total_files         INTEGER NOT NULL DEFAULT 0 CHECK (total_files >= 0),
    valid_images        INTEGER NOT NULL DEFAULT 0 CHECK (valid_images >= 0),
    corrupt_files       INTEGER NOT NULL DEFAULT 0 CHECK (corrupt_files >= 0),
    duplicate_files     INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_files >= 0),
    validation_report   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_datasets_updated_at
BEFORE UPDATE ON datasets
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- 2. IMAGES (Supporting Entity: per-image BDD100K metadata, hash, state, risk)
-- =============================================================================
CREATE TABLE IF NOT EXISTS images (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id          UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    external_image_id   INTEGER NOT NULL CHECK (external_image_id > 0),
    filename            VARCHAR(512) NOT NULL,
    file_path           TEXT NOT NULL,
    sha256              CHAR(64) NOT NULL,
    width               INTEGER CHECK (width IS NULL OR width > 0),
    height              INTEGER CHECK (height IS NULL OR height > 0),
    file_size_bytes     BIGINT CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0),
    source_group        VARCHAR(255),
    split               VARCHAR(32) NOT NULL DEFAULT 'unassigned'
                        CHECK (split IN ('train', 'val', 'calibration', 'test', 'unassigned')),
    is_valid            BOOLEAN NOT NULL DEFAULT TRUE,
    invalid_reason      TEXT,
    status              VARCHAR(32) NOT NULL DEFAULT 'CREATED'
                        CHECK (status IN (
                            'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                            'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                            'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED'
                        )),
    risk_bucket         VARCHAR(32)
                        CHECK (risk_bucket IS NULL OR risk_bucket IN (
                            'SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK'
                        )),
    risk_reasons        JSONB NOT NULL DEFAULT '[]'::jsonb,
    audit_selected      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_images_dataset_external_id UNIQUE (dataset_id, external_image_id)
);

-- Deduplicate valid images by SHA-256 within the same dataset (AC01)
CREATE UNIQUE INDEX IF NOT EXISTS uq_images_dataset_sha256_valid
    ON images (dataset_id, sha256)
    WHERE is_valid = TRUE;

CREATE INDEX IF NOT EXISTS idx_images_dataset_status ON images (dataset_id, status);
CREATE INDEX IF NOT EXISTS idx_images_dataset_risk ON images (dataset_id, risk_bucket);
CREATE INDEX IF NOT EXISTS idx_images_dataset_audit ON images (dataset_id, audit_selected) WHERE audit_selected = TRUE;
CREATE INDEX IF NOT EXISTS idx_images_source_group ON images (dataset_id, source_group);

CREATE TRIGGER trg_images_updated_at
BEFORE UPDATE ON images
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- 3. JOBS (Core Entity #2: Async batch job with max_actions & budget_ms)
-- =============================================================================
CREATE TABLE IF NOT EXISTS jobs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id          UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    status              VARCHAR(32) NOT NULL DEFAULT 'QUEUED'
                        CHECK (status IN (
                            'QUEUED', 'RUNNING', 'COMPLETED',
                            'COMPLETED_WITH_ERRORS', 'FAILED', 'CANCELLED'
                        )),
    max_actions         INTEGER NOT NULL DEFAULT 1 CHECK (max_actions >= 0),
    budget_ms           INTEGER NOT NULL DEFAULT 5000 CHECK (budget_ms >= 0),
    audit_seed          INTEGER NOT NULL DEFAULT 42,
    audit_ratio         DOUBLE PRECISION NOT NULL DEFAULT 0.05
                        CHECK (audit_ratio >= 0.0 AND audit_ratio <= 1.0),
    model_version       VARCHAR(128),
    config_snapshot     JSONB NOT NULL DEFAULT '{}'::jsonb,
    total_count         INTEGER NOT NULL DEFAULT 0 CHECK (total_count >= 0),
    processed_count     INTEGER NOT NULL DEFAULT 0 CHECK (processed_count >= 0),
    failed_count        INTEGER NOT NULL DEFAULT 0 CHECK (failed_count >= 0),
    elapsed_ms          BIGINT NOT NULL DEFAULT 0 CHECK (elapsed_ms >= 0),
    error_message       TEXT,
    started_at          TIMESTAMPTZ,
    finished_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_jobs_dataset_id ON jobs (dataset_id);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs (status);

CREATE TRIGGER trg_jobs_updated_at
BEFORE UPDATE ON jobs
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- 4. JOB_ITEMS (Supporting Entity: per-image checkpoint for 1,000-image batch)
-- =============================================================================
CREATE TABLE IF NOT EXISTS job_items (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id              UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    state               VARCHAR(32) NOT NULL DEFAULT 'CREATED'
                        CHECK (state IN (
                            'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                            'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                            'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED'
                        )),
    actions_used        INTEGER NOT NULL DEFAULT 0 CHECK (actions_used >= 0),
    budget_used_ms      INTEGER NOT NULL DEFAULT 0 CHECK (budget_used_ms >= 0),
    retry_count         INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    error_message       TEXT,
    started_at          TIMESTAMPTZ,
    finished_at         TIMESTAMPTZ,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_job_items_job_image UNIQUE (job_id, image_id)
);

CREATE INDEX IF NOT EXISTS idx_job_items_job_state ON job_items (job_id, state);
CREATE INDEX IF NOT EXISTS idx_job_items_image_id ON job_items (image_id);

CREATE TRIGGER trg_job_items_updated_at
BEFORE UPDATE ON job_items
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- 5. ANNOTATION_VERSIONS (Core Entity #3: Immutable v0, v1, ..., VERIFIED)
-- =============================================================================
CREATE TABLE IF NOT EXISTS annotation_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    job_id              UUID REFERENCES jobs(id) ON DELETE SET NULL,
    parent_version_id   UUID REFERENCES annotation_versions(id) ON DELETE RESTRICT,
    version_number      INTEGER NOT NULL CHECK (version_number >= 0),
    version_tag         VARCHAR(32) NOT NULL,
    status              VARCHAR(32) NOT NULL
                        CHECK (status IN ('PROVISIONAL', 'VERIFIED')),
    source              VARCHAR(64) NOT NULL
                        CHECK (source IN (
                            'yolo_baseline', 'sahi_repair', 'dino_repair',
                            'merged_repair', 'web_draft', 'web_review',
                            'cvat_import', 'ground_truth'
                        )),
    model_version       VARCHAR(128),
    is_baseline         BOOLEAN NOT NULL DEFAULT FALSE,
    diff_summary        JSONB NOT NULL DEFAULT '{}'::jsonb,
    metadata            JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_annotation_versions_image_num UNIQUE (image_id, version_number),
    CONSTRAINT ck_baseline_must_be_provisional CHECK (NOT is_baseline OR status = 'PROVISIONAL')
);

CREATE INDEX IF NOT EXISTS idx_annotation_versions_image_status
    ON annotation_versions (image_id, status);
CREATE INDEX IF NOT EXISTS idx_annotation_versions_job_id
    ON annotation_versions (job_id);

-- Business Rule #2 (AC06 / H2): Protect v0 baseline from UPDATE or DELETE
CREATE OR REPLACE FUNCTION prevent_baseline_version_mutation()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.is_baseline = TRUE OR OLD.version_number = 0 THEN
        RAISE EXCEPTION 'Business Rule Violation: Baseline annotation version v0 (id=%) is immutable and cannot be modified or deleted.', OLD.id
            USING ERRCODE = 'check_violation';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_prevent_baseline_version_mutation
BEFORE UPDATE OR DELETE ON annotation_versions
FOR EACH ROW EXECUTE FUNCTION prevent_baseline_version_mutation();

-- =============================================================================
-- 6. BOXES (Core Entity #4: Bounding boxes in xyxy pixel coordinates)
-- =============================================================================
CREATE TABLE IF NOT EXISTS boxes (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version_id          UUID NOT NULL REFERENCES annotation_versions(id) ON DELETE CASCADE,
    class_id            INTEGER NOT NULL CHECK (class_id >= 0),
    class_name          VARCHAR(128) NOT NULL,
    x1                  DOUBLE PRECISION NOT NULL CHECK (x1 >= 0.0),
    y1                  DOUBLE PRECISION NOT NULL CHECK (y1 >= 0.0),
    x2                  DOUBLE PRECISION NOT NULL,
    y2                  DOUBLE PRECISION NOT NULL,
    confidence          DOUBLE PRECISION CHECK (confidence IS NULL OR (confidence >= 0.0 AND confidence <= 1.0)),
    provenance          VARCHAR(64) NOT NULL DEFAULT 'yolo_baseline'
                        CHECK (provenance IN (
                            'yolo_baseline', 'sahi', 'dino', 'merged',
                            'cvat_import', 'human', 'ground_truth'
                        )),
    diff_status         VARCHAR(32)
                        CHECK (diff_status IS NULL OR diff_status IN (
                            'kept', 'added', 'modified', 'removed'
                        )),
    source_box_id       UUID REFERENCES boxes(id) ON DELETE SET NULL,
    attributes          JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_boxes_valid_xyxy CHECK (x2 > x1 AND y2 > y1)
);

CREATE INDEX IF NOT EXISTS idx_boxes_version_id ON boxes (version_id);
CREATE INDEX IF NOT EXISTS idx_boxes_version_class ON boxes (version_id, class_id);

-- Protect boxes belonging to baseline v0 from UPDATE or DELETE
CREATE OR REPLACE FUNCTION prevent_baseline_box_mutation()
RETURNS TRIGGER AS $$
DECLARE
    v_is_baseline BOOLEAN;
    v_version_num INTEGER;
BEGIN
    SELECT is_baseline, version_number
      INTO v_is_baseline, v_version_num
      FROM annotation_versions
     WHERE id = OLD.version_id;

    IF v_is_baseline = TRUE OR v_version_num = 0 THEN
        RAISE EXCEPTION 'Business Rule Violation: Boxes belonging to baseline version v0 (version_id=%) are immutable.', OLD.version_id
            USING ERRCODE = 'check_violation';
    END IF;
    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_prevent_baseline_box_mutation
BEFORE UPDATE OR DELETE ON boxes
FOR EACH ROW EXECUTE FUNCTION prevent_baseline_box_mutation();

-- =============================================================================
-- 7. ACTION_EVENTS (Core Entity #5: Agent trace, tool calls, fallbacks, budget)
-- =============================================================================
CREATE TABLE IF NOT EXISTS action_events (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id              UUID REFERENCES jobs(id) ON DELETE CASCADE,
    image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    step_index          INTEGER NOT NULL DEFAULT 0 CHECK (step_index >= 0),
    state               VARCHAR(32) NOT NULL
                        CHECK (state IN (
                            'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                            'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                            'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED'
                        )),
    risk_bucket         VARCHAR(32)
                        CHECK (risk_bucket IS NULL OR risk_bucket IN (
                            'SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK'
                        )),
    action              VARCHAR(32) NOT NULL
                        CHECK (action IN (
                            'VALIDATE', 'DETECT', 'CRITIC', 'SAHI', 'DINO',
                            'REVIEW', 'STOP', 'AUDIT', 'EXPORT', 'IMPORT_REVIEW'
                        )),
    tool_status         VARCHAR(32) NOT NULL DEFAULT 'ok'
                        CHECK (tool_status IN (
                            'ok', 'unavailable', 'timeout', 'oom',
                            'error', 'skipped', 'budget_exceeded'
                        )),
    utility_score       DOUBLE PRECISION,
    reason              TEXT NOT NULL,
    latency_ms          INTEGER NOT NULL DEFAULT 0 CHECK (latency_ms >= 0),
    input_version_id    UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
    output_version_id   UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
    payload             JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_action_events_image_step ON action_events (image_id, step_index, created_at);
CREATE INDEX IF NOT EXISTS idx_action_events_job_id ON action_events (job_id);
CREATE INDEX IF NOT EXISTS idx_action_events_risk_action ON action_events (risk_bucket, action);

-- =============================================================================
-- 8. REVIEW_EVENTS (Core Entity #6: Web & CVAT reviews with strict idempotency)
-- =============================================================================
CREATE TABLE IF NOT EXISTS review_events (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id           UUID NOT NULL UNIQUE, -- Idempotency key (AC09 / R07)
    dataset_id          UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    base_version_id     UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
    reviewed_version_id UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
    result_version_id   UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
    idempotency_key     VARCHAR(128),
    payload_hash        CHAR(64),
    source              VARCHAR(32) NOT NULL
                        CHECK (source IN ('web_ui', 'cvat_import')),
    reviewer            VARCHAR(128) NOT NULL DEFAULT 'anonymous',
    complete            BOOLEAN NOT NULL DEFAULT FALSE,
    risk_bucket         VARCHAR(32)
                        CHECK (risk_bucket IS NULL OR risk_bucket IN (
                            'SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK'
                        )),
    evaluated_action    VARCHAR(32)
                        CHECK (evaluated_action IS NULL OR evaluated_action IN (
                            'SAHI', 'DINO', 'REVIEW', 'STOP'
                        )),
    added_boxes         INTEGER NOT NULL DEFAULT 0 CHECK (added_boxes >= 0),
    modified_boxes      INTEGER NOT NULL DEFAULT 0 CHECK (modified_boxes >= 0),
    removed_boxes       INTEGER NOT NULL DEFAULT 0 CHECK (removed_boxes >= 0),
    edit_rate           DOUBLE PRECISION CHECK (edit_rate IS NULL OR edit_rate >= 0.0),
    delta_f1            DOUBLE PRECISION,
    new_fp_rate         DOUBLE PRECISION CHECK (new_fp_rate IS NULL OR (new_fp_rate >= 0.0 AND new_fp_rate <= 1.0)),
    memory_updated      BOOLEAN NOT NULL DEFAULT FALSE,
    memory_skip_reason  VARCHAR(128),
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Business Rule #3: Incomplete reviews can NEVER mark memory_updated = TRUE
    CONSTRAINT ck_review_memory_only_when_complete CHECK (NOT memory_updated OR complete = TRUE)
);

CREATE INDEX IF NOT EXISTS idx_review_events_dataset_id ON review_events (dataset_id);
CREATE INDEX IF NOT EXISTS idx_review_events_image_id ON review_events (image_id);
CREATE INDEX IF NOT EXISTS idx_review_events_complete ON review_events (complete);
CREATE UNIQUE INDEX IF NOT EXISTS uq_review_events_idempotency_key
    ON review_events (idempotency_key)
    WHERE idempotency_key IS NOT NULL;

-- =============================================================================
-- 9. MEMORY_STATS (Core Entity #7: Experience memory per (risk_bucket, action))
-- =============================================================================
CREATE TABLE IF NOT EXISTS memory_stats (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    risk_bucket         VARCHAR(32) NOT NULL
                        CHECK (risk_bucket IN (
                            'SMALL_DENSE', 'MISSING_SUSPECTED', 'AMBIGUOUS', 'LOW_RISK'
                        )),
    action              VARCHAR(32) NOT NULL
                        CHECK (action IN ('SAHI', 'DINO', 'REVIEW', 'STOP')),
    n                   INTEGER NOT NULL DEFAULT 0 CHECK (n >= 0),
    k                   INTEGER NOT NULL DEFAULT 0 CHECK (k >= 0 AND k <= n),
    delta_f1            DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    fp_rate             DOUBLE PRECISION NOT NULL DEFAULT 0.0
                        CHECK (fp_rate >= 0.0 AND fp_rate <= 1.0),
    avg_cost_ms         DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (avg_cost_ms >= 0.0),
    prior_n             DOUBLE PRECISION NOT NULL DEFAULT 5.0 CHECK (prior_n >= 0.0),
    prior_delta_f1      DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    prior_fp_rate       DOUBLE PRECISION NOT NULL DEFAULT 0.05
                        CHECK (prior_fp_rate >= 0.0 AND prior_fp_rate <= 1.0),
    prior_cost_ms       DOUBLE PRECISION NOT NULL DEFAULT 0.0 CHECK (prior_cost_ms >= 0.0),
    stat_source         VARCHAR(32) NOT NULL DEFAULT 'cold_prior'
                        CHECK (stat_source IN ('cold_prior', 'val_calibration', 'observed')),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_memory_stats_bucket_action UNIQUE (risk_bucket, action)
);

CREATE TRIGGER trg_memory_stats_updated_at
BEFORE UPDATE ON memory_stats
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- =============================================================================
-- 10. BENCHMARKS (Supporting Entity: Evaluation reports on independent GT)
-- =============================================================================
CREATE TABLE IF NOT EXISTS benchmarks (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id          UUID REFERENCES datasets(id) ON DELETE SET NULL,
    job_id              UUID REFERENCES jobs(id) ON DELETE SET NULL,
    name                VARCHAR(255) NOT NULL,
    method              VARCHAR(64) NOT NULL,
    split               VARCHAR(32) NOT NULL
                        CHECK (split IN ('train', 'val', 'calibration', 'test', 'unassigned')),
    model_version       VARCHAR(128) NOT NULL,
    checkpoint_path     TEXT,
    image_count         INTEGER NOT NULL DEFAULT 0 CHECK (image_count >= 0),
    precision           DOUBLE PRECISION CHECK (precision IS NULL OR (precision >= 0.0 AND precision <= 1.0)),
    recall              DOUBLE PRECISION CHECK (recall IS NULL OR (recall >= 0.0 AND recall <= 1.0)),
    f1                  DOUBLE PRECISION CHECK (f1 IS NULL OR (f1 >= 0.0 AND f1 <= 1.0)),
    delta_f1            DOUBLE PRECISION,
    new_fp_rate         DOUBLE PRECISION CHECK (new_fp_rate IS NULL OR (new_fp_rate >= 0.0 AND new_fp_rate <= 1.0)),
    edit_rate           DOUBLE PRECISION CHECK (edit_rate IS NULL OR edit_rate >= 0.0),
    avg_latency_ms      DOUBLE PRECISION CHECK (avg_latency_ms IS NULL OR avg_latency_ms >= 0.0),
    unavailable_tools   JSONB NOT NULL DEFAULT '[]'::jsonb,
    details             JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_benchmarks_dataset_id ON benchmarks (dataset_id);
CREATE INDEX IF NOT EXISTS idx_benchmarks_method_split ON benchmarks (method, split);

-- =============================================================================
-- SEED DATA: Cold-Start Priors for MemoryStat (AC07 / R09)
-- =============================================================================
INSERT INTO memory_stats (
    risk_bucket, action, n, k,
    delta_f1, fp_rate, avg_cost_ms,
    prior_n, prior_delta_f1, prior_fp_rate, prior_cost_ms, stat_source
) VALUES
    ('SMALL_DENSE',       'SAHI',   0, 0,  0.08, 0.08, 1200.0, 5.0,  0.08, 0.08, 1200.0, 'cold_prior'),
    ('SMALL_DENSE',       'DINO',   0, 0,  0.04, 0.12, 2500.0, 5.0,  0.04, 0.12, 2500.0, 'cold_prior'),
    ('SMALL_DENSE',       'REVIEW', 0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior'),
    ('SMALL_DENSE',       'STOP',   0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior'),

    ('MISSING_SUSPECTED', 'SAHI',   0, 0,  0.05, 0.10, 1200.0, 5.0,  0.05, 0.10, 1200.0, 'cold_prior'),
    ('MISSING_SUSPECTED', 'DINO',   0, 0,  0.09, 0.14, 2500.0, 5.0,  0.09, 0.14, 2500.0, 'cold_prior'),
    ('MISSING_SUSPECTED', 'REVIEW', 0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior'),
    ('MISSING_SUSPECTED', 'STOP',   0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior'),

    ('AMBIGUOUS',         'SAHI',   0, 0,  0.03, 0.10, 1200.0, 5.0,  0.03, 0.10, 1200.0, 'cold_prior'),
    ('AMBIGUOUS',         'DINO',   0, 0,  0.06, 0.12, 2500.0, 5.0,  0.06, 0.12, 2500.0, 'cold_prior'),
    ('AMBIGUOUS',         'REVIEW', 0, 0,  0.02, 0.00,    0.0, 5.0,  0.02, 0.00,    0.0, 'cold_prior'),
    ('AMBIGUOUS',         'STOP',   0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior'),

    ('LOW_RISK',          'SAHI',   0, 0,  0.00, 0.15, 1200.0, 5.0,  0.00, 0.15, 1200.0, 'cold_prior'),
    ('LOW_RISK',          'DINO',   0, 0,  0.00, 0.18, 2500.0, 5.0,  0.00, 0.18, 2500.0, 'cold_prior'),
    ('LOW_RISK',          'REVIEW', 0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior'),
    ('LOW_RISK',          'STOP',   0, 0,  0.00, 0.00,    0.0, 5.0,  0.00, 0.00,    0.0, 'cold_prior')
ON CONFLICT (risk_bucket, action) DO NOTHING;

-- =============================================================================
-- v2 ACTIVE LEARNING TABLES (11..16 — synced with migration 0002_active_learning)
-- =============================================================================

-- 11. CRITIC_VERSIONS
CREATE TABLE IF NOT EXISTS critic_versions (
    version_id          VARCHAR(128) PRIMARY KEY,
    model_type          VARCHAR(32) NOT NULL
                        CHECK (model_type IN ('heuristic', 'logistic_regression')),
    artifact_path       TEXT,
    artifact_hash       CHAR(64),
    feature_version     VARCHAR(64) NOT NULL,
    config_hash         CHAR(64) NOT NULL,
    train_manifest      JSONB NOT NULL DEFAULT '{}'::jsonb,
    cal_manifest        JSONB NOT NULL DEFAULT '{}'::jsonb,
    cal_metrics         JSONB NOT NULL DEFAULT '{}'::jsonb,
    gate_passed         BOOLEAN NOT NULL DEFAULT FALSE,
    gate_reason         TEXT,
    parent_version_id   VARCHAR(128) REFERENCES critic_versions(version_id) ON DELETE SET NULL,
    is_active           BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_critic_versions_single_active
    ON critic_versions (is_active)
    WHERE is_active = TRUE;

INSERT INTO critic_versions (
    version_id, model_type, artifact_path, artifact_hash,
    feature_version, config_hash, train_manifest, cal_manifest,
    cal_metrics, gate_passed, gate_reason, parent_version_id, is_active
) VALUES (
    'heuristic_v0', 'heuristic', NULL, NULL,
    'al_feat_v1', '4d869c7455e067f712d7ae2245d0830f372125e5c595e37395c82f941bdaef7a',
    '{}'::jsonb, '{}'::jsonb, '{}'::jsonb, TRUE,
    'Initial seeded heuristic Critic (v2 AL-M0)', NULL, TRUE
) ON CONFLICT (version_id) DO NOTHING;

-- 12. CRITIC_SCORES
CREATE TABLE IF NOT EXISTS critic_scores (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    v0_id               UUID NOT NULL REFERENCES annotation_versions(id) ON DELETE RESTRICT,
    critic_version      VARCHAR(128) NOT NULL REFERENCES critic_versions(version_id) ON DELETE RESTRICT,
    feature_version     VARCHAR(64) NOT NULL,
    config_hash         CHAR(64) NOT NULL,
    features            JSONB NOT NULL DEFAULT '{}'::jsonb,
    score               DOUBLE PRECISION NOT NULL CHECK (score >= 0.0 AND score <= 100.0),
    score_type          VARCHAR(32) NOT NULL DEFAULT 'ranking_score'
                        CHECK (score_type = 'ranking_score'),
    risk_flags          JSONB NOT NULL DEFAULT '{}'::jsonb,
    reasons             JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_signals     JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_critic_scores_v0_version_cfg UNIQUE (v0_id, critic_version, config_hash)
);

CREATE INDEX IF NOT EXISTS idx_critic_scores_image_id ON critic_scores (image_id);
CREATE INDEX IF NOT EXISTS idx_critic_scores_version_score ON critic_scores (critic_version, score DESC);

-- 13. LEARNING_ROUNDS
CREATE TABLE IF NOT EXISTS learning_rounds (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id          UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    round_index         INTEGER NOT NULL CHECK (round_index >= 1),
    budget_b            INTEGER NOT NULL CHECK (budget_b >= 0),
    seed                INTEGER NOT NULL DEFAULT 42,
    critic_version      VARCHAR(128) NOT NULL REFERENCES critic_versions(version_id) ON DELETE RESTRICT,
    config_hash         CHAR(64) NOT NULL,
    status              VARCHAR(32) NOT NULL DEFAULT 'QUEUED'
                        CHECK (status IN (
                            'QUEUED', 'SCORING', 'SELECTING', 'READY',
                            'IN_PROGRESS', 'COMPLETED', 'COMPLETED_WITH_ERRORS', 'FAILED'
                        )),
    pool_size           INTEGER NOT NULL DEFAULT 0 CHECK (pool_size >= 0),
    selected_count      INTEGER NOT NULL DEFAULT 0 CHECK (selected_count >= 0),
    top_risk_count      INTEGER NOT NULL DEFAULT 0 CHECK (top_risk_count >= 0),
    audit_count         INTEGER NOT NULL DEFAULT 0 CHECK (audit_count >= 0),
    verified_count      INTEGER NOT NULL DEFAULT 0 CHECK (verified_count >= 0),
    error_count         INTEGER NOT NULL DEFAULT 0 CHECK (error_count >= 0),
    pool_manifest       JSONB NOT NULL DEFAULT '{}'::jsonb,
    metrics_summary     JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message       TEXT,
    started_at          TIMESTAMPTZ,
    finished_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_learning_rounds_dataset_index UNIQUE (dataset_id, round_index)
);

CREATE INDEX IF NOT EXISTS idx_learning_rounds_dataset_id ON learning_rounds (dataset_id);
CREATE INDEX IF NOT EXISTS idx_learning_rounds_status ON learning_rounds (status);

DROP TRIGGER IF EXISTS trg_learning_rounds_updated_at ON learning_rounds;
CREATE TRIGGER trg_learning_rounds_updated_at
BEFORE UPDATE ON learning_rounds
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 14. LEARNING_ROUND_SELECTIONS
CREATE TABLE IF NOT EXISTS learning_round_selections (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    round_id            UUID NOT NULL REFERENCES learning_rounds(id) ON DELETE CASCADE,
    image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    v0_id               UUID NOT NULL REFERENCES annotation_versions(id) ON DELETE RESTRICT,
    critic_score_id     UUID REFERENCES critic_scores(id) ON DELETE SET NULL,
    rank                INTEGER NOT NULL CHECK (rank >= 1),
    selection_source    VARCHAR(16) NOT NULL
                        CHECK (selection_source IN ('top_risk', 'audit')),
    score               DOUBLE PRECISION NOT NULL CHECK (score >= 0.0 AND score <= 100.0),
    reasons             JSONB NOT NULL DEFAULT '[]'::jsonb,
    review_status       VARCHAR(24) NOT NULL DEFAULT 'PENDING'
                        CHECK (review_status IN ('PENDING', 'IN_REVIEW', 'VERIFIED', 'CANCELLED')),
    verified_version_id UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_al_selections_round_image UNIQUE (round_id, image_id)
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_al_open_review_per_image
    ON learning_round_selections (image_id)
    WHERE review_status IN ('PENDING', 'IN_REVIEW');

CREATE INDEX IF NOT EXISTS idx_al_selections_round_rank ON learning_round_selections (round_id, rank);
CREATE INDEX IF NOT EXISTS idx_al_selections_image_status ON learning_round_selections (image_id, review_status);

DROP TRIGGER IF EXISTS trg_learning_round_selections_updated_at ON learning_round_selections;
CREATE TRIGGER trg_learning_round_selections_updated_at
BEFORE UPDATE ON learning_round_selections
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 15. CRITIC_FEEDBACKS
CREATE TABLE IF NOT EXISTS critic_feedbacks (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id              UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    image_id                UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    v0_id                   UUID NOT NULL REFERENCES annotation_versions(id) ON DELETE RESTRICT,
    verified_version_id     UUID NOT NULL REFERENCES annotation_versions(id) ON DELETE RESTRICT,
    review_event_id         UUID REFERENCES review_events(id) ON DELETE SET NULL,
    round_id                UUID REFERENCES learning_rounds(id) ON DELETE SET NULL,
    label_rule_version      VARCHAR(64) NOT NULL,
    y                       SMALLINT NOT NULL CHECK (y IN (0, 1)),
    matched_count           INTEGER NOT NULL DEFAULT 0 CHECK (matched_count >= 0),
    unmatched_v0_count      INTEGER NOT NULL DEFAULT 0 CHECK (unmatched_v0_count >= 0),
    unmatched_verified_count INTEGER NOT NULL DEFAULT 0 CHECK (unmatched_verified_count >= 0),
    error_types             JSONB NOT NULL DEFAULT '[]'::jsonb,
    split                   VARCHAR(32) NOT NULL
                            CHECK (split IN ('train', 'val', 'calibration', 'test', 'unassigned')),
    source_group            VARCHAR(255),
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    superseded_by_id        UUID REFERENCES critic_feedbacks(id) ON DELETE SET NULL,
    details                 JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_critic_feedbacks_active_v0_rule
    ON critic_feedbacks (v0_id, label_rule_version)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_critic_feedbacks_dataset_split_active
    ON critic_feedbacks (dataset_id, split, is_active);
CREATE INDEX IF NOT EXISTS idx_critic_feedbacks_round_id ON critic_feedbacks (round_id);
CREATE INDEX IF NOT EXISTS idx_critic_feedbacks_image_id ON critic_feedbacks (image_id);

-- 16. CRITIC_ACTIVATION_LOGS
CREATE TABLE IF NOT EXISTS critic_activation_logs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    action              VARCHAR(32) NOT NULL
                        CHECK (action IN ('ACTIVATE', 'REJECT_GATE', 'ROLLBACK')),
    from_version_id     VARCHAR(128) REFERENCES critic_versions(version_id) ON DELETE SET NULL,
    to_version_id       VARCHAR(128) REFERENCES critic_versions(version_id) ON DELETE SET NULL,
    actor               VARCHAR(128) NOT NULL DEFAULT 'system',
    reason              TEXT NOT NULL,
    metrics_snapshot    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_critic_activation_logs_created_at
    ON critic_activation_logs (created_at DESC);
