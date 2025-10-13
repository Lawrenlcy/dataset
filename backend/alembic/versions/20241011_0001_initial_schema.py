"""Initial schema

Revision ID: 20241011_0001
Revises: 
Create Date: 2025-10-11 23:10:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "20241011_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    user_role = sa.Enum("admin", "leader", "user", name="user_role")
    product_status = sa.Enum("on", "off", name="product_status")
    group_status = sa.Enum("待成团", "已成团", "已失效", name="group_status")
    order_status = sa.Enum("待支付", "待成团", "已成团", "待取件", "已取件", "交易成功", "已取消", name="order_status")
    leader_status = sa.Enum("PENDING", "APPROVED", "REJECTED", name="leader_status")
    review_target = sa.Enum("product", "leader", name="review_target")
    alert_type = sa.Enum("stock_low", "timeout", "custom", name="alert_type")

    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("phone", sa.String(length=20), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("nickname", sa.String(length=50)),
        sa.Column("role", user_role, nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "level_rules",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("level_code", sa.String(length=20), nullable=False, unique=True),
        sa.Column("min_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("discount_rate", sa.Numeric(5, 2), nullable=False),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "categories",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("parent_id", sa.BigInteger(), sa.ForeignKey("categories.id", ondelete="SET NULL")),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("sort", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "products",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("category_id", sa.BigInteger(), sa.ForeignKey("categories.id", ondelete="SET NULL")),
        sa.Column("leader_id", sa.BigInteger(), sa.ForeignKey("leaders.id", ondelete="SET NULL")),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("cover_url", sa.String(length=255)),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("group_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("status", product_status, nullable=False, server_default="on"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "leaders",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("id_card", sa.String(length=32), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", leader_status, nullable=False, server_default="PENDING"),
        sa.Column("bank_account", sa.String(length=64)),
        sa.Column("commission_rate", sa.Numeric(5, 2), nullable=False, server_default="5.00"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "inventories",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("stock", sa.Integer(), nullable=False),
        sa.Column("low_threshold", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("locked_qty", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "user_levels",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column(
            "level_code",
            sa.String(length=20),
            sa.ForeignKey("level_rules.level_code", ondelete="RESTRICT", onupdate="CASCADE"),
            nullable=False,
        ),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expired_at", sa.DateTime(timezone=True)),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "group_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("leader_id", sa.BigInteger(), sa.ForeignKey("leaders.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("required_qty", sa.Integer(), nullable=False),
        sa.Column("current_qty", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("limit_per_user", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", group_status, nullable=False, server_default="待成团"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("group_events.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("status", order_status, nullable=False, server_default="待成团"),
        sa.Column("total_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("pay_channel", sa.Enum("balance", "wechat", "alipay", "cash", name="pay_channel"), nullable=True),
        sa.Column("pay_reference", sa.String(length=64)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "order_items",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.BigInteger(), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("subtotal", sa.Numeric(10, 2), nullable=False),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "pickup_points",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("contact", sa.String(length=30)),
        sa.Column("leader_id", sa.BigInteger(), sa.ForeignKey("leaders.id", ondelete="SET NULL")),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "pickups",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.BigInteger(), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("qrcode", sa.String(length=64), nullable=False),
        sa.Column("picked_at", sa.DateTime(timezone=True)),
        sa.Column("pickup_point_id", sa.BigInteger(), sa.ForeignKey("pickup_points.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "commissions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("leader_id", sa.BigInteger(), sa.ForeignKey("leaders.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("order_id", sa.BigInteger(), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("settled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("settled_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "reviews",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("order_id", sa.BigInteger(), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("target_type", review_target, nullable=False),
        sa.Column("target_id", sa.BigInteger(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("content", sa.String(length=500)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id", ondelete="SET NULL")),
        sa.Column("type", alert_type, nullable=False),
        sa.Column("message", sa.String(length=255), nullable=False),
        sa.Column("handled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("handled_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            server_onupdate=sa.func.now(),
        ),
        mysql_charset="utf8mb4",
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("actor_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("entity", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.BigInteger(), nullable=False),
        sa.Column("payload", mysql.JSON()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        mysql_charset="utf8mb4",
    )


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_table("alerts")
    op.drop_table("reviews")
    op.drop_table("commissions")
    op.drop_table("pickups")
    op.drop_table("pickup_points")
    op.drop_table("order_items")
    op.drop_table("orders")
    op.drop_table("group_events")
    op.drop_table("user_levels")
    op.drop_table("inventories")
    op.drop_table("leaders")
    op.drop_table("products")
    op.drop_table("categories")
    op.drop_table("level_rules")
    op.drop_table("users")
