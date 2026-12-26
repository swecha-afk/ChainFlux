"""initial NovaMart schema

Revision ID: 20261226_001
Revises:
"""

revision = "20261226_001"
down_revision = None
branch_labels = None
depends_on = None

from alembic import op
from chainflux.db.models import Base


def upgrade() -> None:
    Base.metadata.create_all(op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(op.get_bind())
