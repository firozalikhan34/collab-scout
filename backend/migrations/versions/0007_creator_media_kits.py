"""Private creator media kit drafts."""
from alembic import op
import sqlalchemy as sa

revision="0007_creator_media_kits"
down_revision="0006_admin_integrations"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("creator_media_kits",
        sa.Column("user_id",sa.Integer,sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("payload",sa.JSON(),nullable=False),
        sa.Column("updated_at",sa.DateTime(),nullable=False))

def downgrade():
    op.drop_table("creator_media_kits")
