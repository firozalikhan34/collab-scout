from alembic import op
import sqlalchemy as sa
revision="0003_social_history"
down_revision="0002_social"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("social_snapshots",sa.Column("encrypted_token",sa.String(8192),nullable=True))
    op.add_column("social_snapshots",sa.Column("sync_error",sa.String(200),nullable=True))
    op.create_table("social_history",sa.Column("snapshot_id",sa.Integer,primary_key=True),sa.Column("day",sa.String(10),primary_key=True),sa.Column("metrics",sa.JSON,nullable=False))
def downgrade():
    op.drop_table("social_history")
    op.drop_column("social_snapshots","sync_error")
    op.drop_column("social_snapshots","encrypted_token")
