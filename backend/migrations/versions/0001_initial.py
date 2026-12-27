"""Create the commerce, conversation and authentication tables."""
from alembic import op
from backend.app.models.schema import DDL,TABLES

revision="0001"
down_revision=None

def upgrade():
    for statement in DDL:
        op.execute(statement)

def downgrade():
    for name in reversed(TABLES):
        op.drop_table(name)
