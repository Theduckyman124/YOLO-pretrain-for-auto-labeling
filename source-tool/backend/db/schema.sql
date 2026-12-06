-- =============================================================================
-- M24: Memory-Augmented Agentic AI for Self-Correcting Object Detection Annotation
-- PostgreSQL 16+ Database Schema (10 tables: 7 Core Entities + 3 Supporting Tables)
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
                            'VERIFIED', 'FAILED', 'CANCELLED'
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
                            'VERIFIED', 'FAILED', 'CANCELLED'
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
                            'VERIFIED', 'FAILED', 'CANCELLED'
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
    result_version_id   UUID REFERENCES annotation_versions(id) ON DELETE SET NULL,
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
