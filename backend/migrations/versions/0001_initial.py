from alembic import op
import sqlalchemy as sa
revision="0001_initial"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("users",sa.Column("id",sa.Integer,primary_key=True),sa.Column("email",sa.String(254),nullable=False,unique=True),sa.Column("password",sa.String(255),nullable=False),sa.Column("profile",sa.JSON,nullable=False),sa.Column("plan",sa.String(20),nullable=False),sa.Column("paid_until",sa.DateTime,nullable=True))
    op.create_table("searches",sa.Column("id",sa.Integer,primary_key=True),sa.Column("user_id",sa.Integer,nullable=False,index=True),sa.Column("niche",sa.String(100),nullable=False),sa.Column("results",sa.JSON,nullable=False),sa.Column("created_at",sa.DateTime,nullable=False))
    op.create_table("brands",sa.Column("id",sa.Integer,primary_key=True),sa.Column("name",sa.String(200),nullable=False),sa.Column("niche",sa.String(100),nullable=False,index=True),sa.Column("country",sa.String(100),nullable=False),sa.Column("city",sa.String(100),nullable=False),sa.Column("website",sa.String(500),nullable=False),sa.Column("email",sa.String(254),nullable=False),sa.Column("phone",sa.String(50),nullable=False),sa.Column("source",sa.String(500),nullable=False))
    op.create_table("payments",sa.Column("id",sa.String(64),primary_key=True),sa.Column("user_id",sa.Integer,nullable=False,index=True),sa.Column("plan",sa.String(20),nullable=False),sa.Column("amount",sa.Integer,nullable=False),sa.Column("status",sa.String(20),nullable=False),sa.Column("created_at",sa.DateTime,nullable=False))
    op.create_table("google_identities",sa.Column("subject",sa.String(255),primary_key=True),sa.Column("user_id",sa.Integer,nullable=False,unique=True))
def downgrade():
    for name in ("google_identities","payments","brands","searches","users"): op.drop_table(name)
