"""Creator referral balances and separate brand accounts."""
from alembic import op
import sqlalchemy as sa

revision="0009_growth_accounts"
down_revision="0008_creator_portfolios"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("users",sa.Column("account_type",sa.String(20),nullable=False,server_default="creator"))
    op.add_column("users",sa.Column("referral_code",sa.String(32),nullable=True))
    op.create_index("uq_users_referral_code","users",["referral_code"],unique=True)
    for column in ("referral_reward_count","referral_bonus_earned","referral_bonus_used"):
        op.add_column("users",sa.Column(column,sa.Integer(),nullable=False,server_default="0"))
    op.create_table("creator_referrals",
        sa.Column("invitee_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("referrer_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
        sa.Column("status",sa.String(20),nullable=False),
        sa.Column("created_at",sa.DateTime(),nullable=False),
        sa.Column("completed_at",sa.DateTime(),nullable=True))
    op.create_index("ix_creator_referrals_referrer_id","creator_referrals",["referrer_id"])
    op.create_table("brand_account_profiles",
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("payload",sa.JSON(),nullable=False),
        sa.Column("status",sa.String(20),nullable=False),
        sa.Column("review_note",sa.String(500),nullable=False),
        sa.Column("updated_at",sa.DateTime(),nullable=False))
    op.create_index("ix_brand_account_profiles_status","brand_account_profiles",["status"])

def downgrade():
    op.drop_table("brand_account_profiles")
    op.drop_table("creator_referrals")
    op.drop_index("uq_users_referral_code",table_name="users")
    for column in ("referral_bonus_used","referral_bonus_earned","referral_reward_count","referral_code","account_type"):
        op.drop_column("users",column)
