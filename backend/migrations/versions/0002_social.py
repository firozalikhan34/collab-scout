from alembic import op
import sqlalchemy as sa
revision="0002_social"
down_revision="0001_initial"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("social_snapshots",sa.Column("id",sa.Integer,primary_key=True),sa.Column("user_id",sa.Integer,index=True,nullable=False),sa.Column("platform",sa.String(20),nullable=False),sa.Column("account_id",sa.String(255),nullable=False),sa.Column("metrics",sa.JSON,nullable=False))
    op.create_table("social_states",sa.Column("nonce",sa.String(64),primary_key=True),sa.Column("user_id",sa.Integer,index=True,nullable=False),sa.Column("provider",sa.String(20),nullable=False),sa.Column("expires",sa.DateTime,nullable=False))
def downgrade():
    op.drop_table("social_states")
    op.drop_table("social_snapshots")
