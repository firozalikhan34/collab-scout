"""Moderated campaigns, private applications and durable external API budgets."""
from alembic import op
import sqlalchemy as sa

revision="0010_marketplace_budget"
down_revision="0009_growth_accounts"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("campaigns",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("brand_user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
        sa.Column("payload",sa.JSON(),nullable=False),sa.Column("niche",sa.String(100),nullable=False),
        sa.Column("platform",sa.String(20),nullable=False),sa.Column("deadline",sa.String(10),nullable=False),
        sa.Column("status",sa.String(20),nullable=False),sa.Column("review_note",sa.String(500),nullable=False),
        sa.Column("updated_at",sa.DateTime(),nullable=False))
    for col in ("brand_user_id","niche","deadline","status"):
        op.create_index("ix_campaigns_"+col,"campaigns",[col])
    op.create_table("campaign_applications",
        sa.Column("campaign_id",sa.Integer(),sa.ForeignKey("campaigns.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("creator_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("payload",sa.JSON(),nullable=False),sa.Column("status",sa.String(20),nullable=False),
        sa.Column("created_at",sa.DateTime(),nullable=False),sa.Column("updated_at",sa.DateTime(),nullable=False))
    op.create_index("ix_campaign_applications_creator_id","campaign_applications",["creator_id"])
    config=op.create_table("provider_budget",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("policy",sa.JSON(),nullable=False))
    op.create_table("provider_usage",
        sa.Column("provider",sa.String(20),primary_key=True),sa.Column("period",sa.String(10),primary_key=True),
        sa.Column("scope",sa.String(40),primary_key=True),sa.Column("requests",sa.Integer(),nullable=False),
        sa.Column("estimated_milli_inr",sa.BigInteger(),nullable=False))
    op.bulk_insert(config,[{"id":1,"policy":{
        "brave":{"enabled":True,"daily":20,"monthly":300},
        "overpass":{"enabled":True,"daily":60,"monthly":1000},
        "crawler":{"enabled":False,"daily":80,"monthly":1500},
        "free_daily":3,"free_monthly":10,"paid_daily":12,"paid_monthly":60,
        "admin_daily":30,"admin_monthly":200,
        "brave_inr_per_1000":500,"monthly_budget_inr":150}}])

def downgrade():
    op.drop_table("provider_usage")
    op.drop_table("provider_budget")
    op.drop_table("campaign_applications")
    op.drop_table("campaigns")
