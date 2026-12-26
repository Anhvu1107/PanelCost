"""Account access and history."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "c983ac0b614f"
down_revision = "af41a0b05bcb"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("permissions", JSONB(none_as_null=True)))
    op.add_column(
        "users",
        sa.Column("active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.add_column(
        "users", sa.Column("revision", sa.Integer(), server_default="1", nullable=False)
    )
    op.create_check_constraint(
        "ck_user_role", "users", "role in ('sales','manager','warehouse','admin')"
    )
    op.create_table(
        "account_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "actor", sa.String(64), sa.ForeignKey("users.username"), nullable=False
        ),
        sa.Column(
            "username", sa.String(64), sa.ForeignKey("users.username"), nullable=False
        ),
        sa.Column(
            "at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("before", JSONB(none_as_null=True)),
        sa.Column("after", JSONB, nullable=False),
        sa.Column("password_reset", sa.Boolean(), nullable=False),
    )


def downgrade():
    # The old app ignores locked accounts and custom grants. Do not silently restore access.
    op.execute("""
    DO $$ BEGIN
        IF EXISTS (SELECT 1 FROM users WHERE role='admin' OR NOT active OR permissions IS NOT NULL) THEN
            RAISE EXCEPTION 'Archive account events and resolve admin, locked and custom accounts before downgrade';
        END IF;
    END $$;
    """)
    op.drop_table("account_events")
    op.drop_constraint("ck_user_role", "users", type_="check")
    for column in ("revision", "active", "permissions"):
        op.drop_column("users", column)
