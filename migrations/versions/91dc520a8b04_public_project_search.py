"""Store public search quotas, blocks and alerts."""
from alembic import op
import sqlalchemy as sa

revision = "91dc520a8b04"
down_revision = "01e8c524990d"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "public_search_state",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("enabled", sa.Boolean, nullable=False),
        *[sa.Column(name, sa.Integer, nullable=False)
          for name in ("day", "admitted", "refused", "alerts")],
    )
    op.create_table(
        "public_search_ip",
        sa.Column("address", sa.String(45), primary_key=True),
        sa.Column("blocked", sa.Boolean, nullable=False),
        sa.Column("updated_at", sa.BigInteger, nullable=False),
        sa.Column("period_started", sa.BigInteger, nullable=False),
        *[sa.Column(name, sa.Integer, nullable=False) for name in (
            "minute", "minute_admitted", "day", "day_admitted", "admitted", "refused",
        )],
        sa.Column("first_refusal", sa.BigInteger),
        sa.Column("recent_refusals", sa.JSON, nullable=False),
        sa.Column("alert_at", sa.BigInteger, nullable=False),
    )
    op.create_index("ix_public_search_ip_updated_at", "public_search_ip", ["updated_at"])
    op.create_table(
        "public_search_alert",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("created_at", sa.BigInteger, nullable=False),
        sa.Column("attempt_at", sa.BigInteger, nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
    )
    op.create_index("ix_public_search_alert_created_at", "public_search_alert", ["created_at"])


def downgrade():
    op.drop_table("public_search_alert")
    op.drop_table("public_search_ip")
    op.drop_table("public_search_state")
