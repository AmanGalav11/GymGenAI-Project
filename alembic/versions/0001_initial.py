"""
Initial migration — create all tables.
Revision: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("users",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("email", sa.String(), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("role", sa.Enum("MEMBER", "ADMIN", name="user_role"), nullable=False, server_default="MEMBER"),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table("profiles",
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("gender", sa.String(10), nullable=True),
        sa.Column("dob", sa.Date(), nullable=True),
        sa.Column("height_cm", sa.Float(), nullable=True),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("activity_level", sa.String(20), nullable=True),
        sa.Column("goal", sa.String(20), nullable=True),
        sa.Column("dietary_prefs", sa.String(50), nullable=True),
        sa.Column("allergies", sa.JSON(), nullable=True),
        sa.Column("timezone", sa.String(50), server_default="UTC"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table("plans",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("price_cents", sa.Integer(), server_default="0"),
        sa.Column("currency", sa.String(3), server_default="USD"),
        sa.Column("billing_period", sa.String(20), server_default="monthly"),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
    )

    op.create_table("memberships",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("trial_end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), server_default="trial"),
        sa.Column("plan_id", sa.String(), sa.ForeignKey("plans.id"), nullable=True),
    )
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])

    op.create_table("payments",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_id", sa.String(), sa.ForeignKey("plans.id"), nullable=True),
        sa.Column("provider", sa.String(20), server_default="stripe"),
        sa.Column("status", sa.String(20), server_default="pending"),
        sa.Column("amount_cents", sa.Integer(), server_default="0"),
        sa.Column("invoice_url", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table("diet_targets",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date_effective", sa.Date(), nullable=False),
        sa.Column("tdee", sa.Float(), nullable=False),
        sa.Column("target_calories", sa.Float(), nullable=False),
        sa.Column("protein_g", sa.Float(), nullable=False),
        sa.Column("carbs_g", sa.Float(), nullable=False),
        sa.Column("fats_g", sa.Float(), nullable=False),
        sa.Column("macro_split", sa.JSON(), nullable=False),
    )
    op.create_index("ix_diet_targets_user_id", "diet_targets", ["user_id"])

    op.create_table("food_items",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("brand", sa.String(), nullable=True),
        sa.Column("serving_qty", sa.Float(), server_default="100"),
        sa.Column("serving_unit", sa.String(20), server_default="g"),
        sa.Column("kcal_per_serv", sa.Float(), nullable=False),
        sa.Column("protein_g", sa.Float(), server_default="0"),
        sa.Column("carbs_g", sa.Float(), server_default="0"),
        sa.Column("fats_g", sa.Float(), server_default="0"),
        sa.Column("fiber_g", sa.Float(), server_default="0"),
        sa.Column("sugar_g", sa.Float(), server_default="0"),
        sa.Column("sodium_mg", sa.Float(), server_default="0"),
        sa.Column("source", sa.String(30), server_default="seed"),
    )
    op.create_index("ix_food_items_name", "food_items", ["name"])

    op.create_table("meal_logs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("logged_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("food_item_id", sa.String(), sa.ForeignKey("food_items.id"), nullable=True),
        sa.Column("custom_json", sa.JSON(), nullable=True),
        sa.Column("servings", sa.Float(), server_default="1"),
        sa.Column("meal_type", sa.String(20), server_default="snack"),
        sa.Column("totals_cache", sa.JSON(), nullable=True),
    )
    op.create_index("ix_meal_logs_user_id", "meal_logs", ["user_id"])

    op.create_table("diet_notes",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("text", sa.String(), nullable=True),
        sa.Column("mood", sa.String(20), nullable=True),
        sa.Column("energy", sa.Integer(), nullable=True),
        sa.Column("sleep_hours", sa.Float(), nullable=True),
    )
    op.create_index("ix_diet_notes_user_id", "diet_notes", ["user_id"])

    op.create_table("diet_plans",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_json", sa.JSON(), nullable=False),
        sa.Column("generated_by", sa.String(20), server_default="ai"),
        sa.Column("locked", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_diet_plans_user_id", "diet_plans", ["user_id"])

    op.create_table("offers",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("image_url", sa.String(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("audience_filter_json", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
    )

    op.create_table("admin_events",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("admin_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("target", sa.String(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table("chat_sessions",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_chat_sessions_user_id", "chat_sessions", ["user_id"])

    op.create_table("chat_messages",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("session_id", sa.String(), sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.String(), nullable=False),
        sa.Column("tokens", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"])


def downgrade():
    for table in ["chat_messages", "chat_sessions", "admin_events", "offers",
                  "diet_plans", "diet_notes", "meal_logs", "food_items",
                  "diet_targets", "payments", "memberships", "plans",
                  "profiles", "users"]:
        op.drop_table(table)
    op.execute("DROP TYPE IF EXISTS user_role")
