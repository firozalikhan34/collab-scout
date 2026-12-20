"""Admin settings, curated brands and Cashfree order environment."""
import os
from alembic import op
import sqlalchemy as sa

revision="0006_admin_integrations"
down_revision="0005_saved_brands"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("integration_settings",
        sa.Column("name",sa.String(50),primary_key=True),
        sa.Column("payload",sa.Text(),nullable=False))
    op.add_column("brands",sa.Column("curated",sa.Boolean(),nullable=False,server_default=sa.false()))
    op.add_column("payments",sa.Column("gateway_mode",sa.String(20),nullable=False,server_default="sandbox"))
    # Existing orders have no recorded environment. Default to the previously configured mode;
    # set CASHFREE_LEGACY_MODE explicitly before migration if the old environment differed.
    mode=os.getenv("CASHFREE_LEGACY_MODE",os.getenv("CASHFREE_MODE","sandbox"))
    if mode not in ("sandbox","production"):
        raise ValueError("CASHFREE_LEGACY_MODE must be sandbox or production")
    payments=sa.table("payments",sa.column("gateway_mode",sa.String(20)))
    op.execute(payments.update().values(gateway_mode=mode))

def downgrade():
    op.drop_column("payments","gateway_mode")
    op.drop_column("brands","curated")
    op.drop_table("integration_settings")
