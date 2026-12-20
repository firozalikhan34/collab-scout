"""Opt-in public creator portfolios."""
from alembic import op
import sqlalchemy as sa

revision="0008_creator_portfolios"
down_revision="0007_creator_media_kits"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("creator_portfolios",
        sa.Column("user_id",sa.Integer,sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("slug",sa.String(50),nullable=False,unique=True),
        sa.Column("published",sa.Boolean(),nullable=False),
        sa.Column("payload",sa.JSON(),nullable=False),
        sa.Column("options",sa.JSON(),nullable=False),
        sa.Column("updated_at",sa.DateTime(),nullable=False))

def downgrade():
    op.drop_table("creator_portfolios")
