from alembic import op
import sqlalchemy as sa
revision="0004_email"
down_revision="0003_social_history"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("users",sa.Column("email_verified",sa.Boolean,nullable=False,server_default=sa.false()))
    op.add_column("users",sa.Column("auth_version",sa.Integer,nullable=False,server_default="0"))
    op.execute("UPDATE users SET email_verified=1 WHERE id IN (SELECT user_id FROM google_identities)")
    op.create_table("email_actions",sa.Column("digest",sa.String(64),primary_key=True),sa.Column("user_id",sa.Integer,index=True,nullable=False),sa.Column("purpose",sa.String(20),nullable=False),sa.Column("expires",sa.DateTime,nullable=False))
def downgrade():
    op.drop_table("email_actions")
    op.drop_column("users","auth_version")
    op.drop_column("users","email_verified")
