"""Active Learning for Critic schema extension (6 tables, locks, IN_REVIEW, heuristic_v0 seed).

Revision ID: 0002_active_learning
Revises: 0001_initial_schema
Create Date: 2026-12-09
"""
# ruff: noqa: E501
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0002_active_learning"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_CONFIG_HASH = "4d869c7455e067f712d7ae2245d0830f372125e5c595e37395c82f941bdaef7a"


def upgrade() -> None:
    # 1. Extend status/state CHECK constraints to allow 'IN_REVIEW' (idempotent)
    op.execute(
        """
        DO $$
        DECLARE
            r RECORD;
        BEGIN
            FOR r IN
                SELECT conname
                  FROM pg_constraint
                 WHERE conrelid = 'images'::regclass
                   AND contype = 'c'
                   AND pg_get_constraintdef(oid) LIKE '%status%'
            LOOP
                EXECUTE format('ALTER TABLE images DROP CONSTRAINT IF EXISTS %I', r.conname);
            END LOOP;

            ALTER TABLE images
                ADD CONSTRAINT ck_images_status CHECK (status IN (
                    'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                    'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                    'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED'
                ));

            FOR r IN
                SELECT conname
                  FROM pg_constraint
                 WHERE conrelid = 'job_items'::regclass
                   AND contype = 'c'
                   AND pg_get_constraintdef(oid) LIKE '%state%'
            LOOP
                EXECUTE format('ALTER TABLE job_items DROP CONSTRAINT IF EXISTS %I', r.conname);
            END LOOP;

            ALTER TABLE job_items
                ADD CONSTRAINT ck_job_items_state CHECK (state IN (
                    'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                    'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                    'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED'
                ));

            FOR r IN
                SELECT conname
                  FROM pg_constraint
                 WHERE conrelid = 'action_events'::regclass
                   AND contype = 'c'
                   AND pg_get_constraintdef(oid) LIKE '%state%'
            LOOP
                EXECUTE format('ALTER TABLE action_events DROP CONSTRAINT IF EXISTS %I', r.conname);
            END LOOP;

            ALTER TABLE action_events
                ADD CONSTRAINT ck_action_events_state CHECK (state IN (
                    'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                    'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                    'IN_REVIEW', 'VERIFIED', 'FAILED', 'CANCELLED'
                ));
        END $$;
        """
    )

    # 2. Additive columns on review_events for strict v2 idempotency & version conflict checks
    op.execute(
        """
        ALTER TABLE review_events
            ADD COLUMN IF NOT EXISTS reviewed_version_id UUID REFERENCES annotation_versions(id) ON DELETE SET NULL;
        ALTER TABLE review_events
            ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(128);
        ALTER TABLE review_events
            ADD COLUMN IF NOT EXISTS payload_hash CHAR(64);

        CREATE UNIQUE INDEX IF NOT EXISTS uq_review_events_idempotency_key
            ON review_events (idempotency_key)
            WHERE idempotency_key IS NOT NULL;
        """
    )

    # 3. Create 6 Active Learning tables + indexes + locks
    op.execute(
        f"""
        -- 11. CRITIC_VERSIONS
        CREATE TABLE IF NOT EXISTS critic_versions (
            version_id          VARCHAR(128) PRIMARY KEY,
            model_type          VARCHAR(32) NOT NULL
                                CHECK (model_type IN ('heuristic', 'logistic_regression')),
            artifact_path       TEXT,
            artifact_hash       CHAR(64),
            feature_version     VARCHAR(64) NOT NULL,
            config_hash         CHAR(64) NOT NULL,
            train_manifest      JSONB NOT NULL DEFAULT '{{}}'::jsonb,
            cal_manifest        JSONB NOT NULL DEFAULT '{{}}'::jsonb,
            cal_metrics         JSONB NOT NULL DEFAULT '{{}}'::jsonb,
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
            'al_feat_v1', '{DEFAULT_CONFIG_HASH}', '{{}}'::jsonb, '{{}}'::jsonb,
            '{{}}'::jsonb, TRUE, 'Initial seeded heuristic Critic (v2 AL-M0)', NULL, TRUE
        ) ON CONFLICT (version_id) DO NOTHING;

        -- 12. CRITIC_SCORES
        CREATE TABLE IF NOT EXISTS critic_scores (
            id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            image_id            UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
            v0_id               UUID NOT NULL REFERENCES annotation_versions(id) ON DELETE RESTRICT,
            critic_version      VARCHAR(128) NOT NULL REFERENCES critic_versions(version_id) ON DELETE RESTRICT,
            feature_version     VARCHAR(64) NOT NULL,
            config_hash         CHAR(64) NOT NULL,
            features            JSONB NOT NULL DEFAULT '{{}}'::jsonb,
            score               DOUBLE PRECISION NOT NULL CHECK (score >= 0.0 AND score <= 100.0),
            score_type          VARCHAR(32) NOT NULL DEFAULT 'ranking_score'
                                CHECK (score_type = 'ranking_score'),
            risk_flags          JSONB NOT NULL DEFAULT '{{}}'::jsonb,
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
            pool_manifest       JSONB NOT NULL DEFAULT '{{}}'::jsonb,
            metrics_summary     JSONB NOT NULL DEFAULT '{{}}'::jsonb,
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

        -- Concurrency lock: at most ONE open review (PENDING or IN_REVIEW) per image across rounds
        CREATE UNIQUE INDEX IF NOT EXISTS uq_al_open_review_per_image
            ON learning_round_selections (image_id)
            WHERE review_status IN ('PENDING', 'IN_REVIEW');

        CREATE INDEX IF NOT EXISTS idx_al_selections_round_rank ON learning_round_selections (round_id, rank);
        CREATE INDEX IF NOT EXISTS idx_al_selections_image_status ON learning_round_selections (image_id, review_status);

        DROP TRIGGER IF EXISTS trg_learning_round_selections_updated_at ON learning_round_selections;
        CREATE TRIGGER trg_learning_round_selections_updated_at
        BEFORE UPDATE ON learning_round_selections
        FOR EACH ROW EXECUTE FUNCTION set_updated_at();

        -- 15. CRITIC_FEEDBACKS (Append-only history; single active feedback per (v0_id, label_rule_version))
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
            details                 JSONB NOT NULL DEFAULT '{{}}'::jsonb,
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
            metrics_snapshot    JSONB NOT NULL DEFAULT '{{}}'::jsonb,
            created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
        );

        CREATE INDEX IF NOT EXISTS idx_critic_activation_logs_created_at
            ON critic_activation_logs (created_at DESC);
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TABLE IF EXISTS critic_activation_logs CASCADE;
        DROP TABLE IF EXISTS critic_feedbacks CASCADE;
        DROP TABLE IF EXISTS learning_round_selections CASCADE;
        DROP TABLE IF EXISTS learning_rounds CASCADE;
        DROP TABLE IF EXISTS critic_scores CASCADE;
        DROP TABLE IF EXISTS critic_versions CASCADE;

        DROP INDEX IF EXISTS uq_review_events_idempotency_key;
        ALTER TABLE review_events DROP COLUMN IF EXISTS payload_hash;
        ALTER TABLE review_events DROP COLUMN IF EXISTS idempotency_key;
        ALTER TABLE review_events DROP COLUMN IF EXISTS reviewed_version_id;

        UPDATE images SET status = 'REVIEW_REQUIRED' WHERE status = 'IN_REVIEW';
        UPDATE job_items SET state = 'REVIEW_REQUIRED' WHERE state = 'IN_REVIEW';
        UPDATE action_events SET state = 'REVIEW_REQUIRED' WHERE state = 'IN_REVIEW';

        ALTER TABLE images DROP CONSTRAINT IF EXISTS ck_images_status;
        ALTER TABLE images
            ADD CONSTRAINT ck_images_status CHECK (status IN (
                'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                'VERIFIED', 'FAILED', 'CANCELLED'
            ));

        ALTER TABLE job_items DROP CONSTRAINT IF EXISTS ck_job_items_state;
        ALTER TABLE job_items
            ADD CONSTRAINT ck_job_items_state CHECK (state IN (
                'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                'VERIFIED', 'FAILED', 'CANCELLED'
            ));

        ALTER TABLE action_events DROP CONSTRAINT IF EXISTS ck_action_events_state;
        ALTER TABLE action_events
            ADD CONSTRAINT ck_action_events_state CHECK (state IN (
                'CREATED', 'VALIDATED', 'DETECTING', 'CRITIQUING',
                'ROUTING', 'REPAIRING', 'PROVISIONAL', 'REVIEW_REQUIRED',
                'VERIFIED', 'FAILED', 'CANCELLED'
            ));
        """
    )
