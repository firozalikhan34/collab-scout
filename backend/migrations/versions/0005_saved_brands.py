from alembic import op
import sqlalchemy as sa

revision="0005_saved_brands"
down_revision="0004_email"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("brands",sa.Column("sourced_at",sa.DateTime,nullable=True))
    op.create_table(
        "saved_brands",
        sa.Column("user_id",sa.Integer,primary_key=True),
        sa.Column("brand_id",sa.Integer,primary_key=True),
        sa.Column("status",sa.String(20),nullable=False),
        sa.Column("created_at",sa.DateTime,nullable=False),
        sa.Column("updated_at",sa.DateTime,nullable=False),
    )

def downgrade():
    op.drop_table("saved_brands")
    op.drop_column("brands","sourced_at")
