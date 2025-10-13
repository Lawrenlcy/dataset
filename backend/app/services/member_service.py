"""
会员等级服务
简单的会员体系：根据成长值划分等级，提供不同折扣
"""
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


# 会员等级定义
MEMBER_LEVELS = {
    1: {"name": "普通会员", "min_exp": 0, "discount": Decimal("1.00")},  # 无折扣
    2: {"name": "铜牌会员", "min_exp": 100, "discount": Decimal("0.98")},  # 98折
    3: {"name": "银牌会员", "min_exp": 500, "discount": Decimal("0.95")},  # 95折
    4: {"name": "金牌会员", "min_exp": 1000, "discount": Decimal("0.92")},  # 92折
    5: {"name": "钻石会员", "min_exp": 2000, "discount": Decimal("0.90")},  # 9折
}


def get_level_by_exp(exp: int) -> dict:
    """根据成长值获取会员等级信息"""
    for level in reversed(range(1, 6)):
        level_info = MEMBER_LEVELS[level]
        if exp >= level_info["min_exp"]:
            return {
                "level": level,
                "name": level_info["name"],
                "discount": float(level_info["discount"]),
                "current_exp": exp,
                "next_level_exp": MEMBER_LEVELS.get(level + 1, {}).get("min_exp", None)
            }
    return {
        "level": 1,
        "name": MEMBER_LEVELS[1]["name"],
        "discount": float(MEMBER_LEVELS[1]["discount"]),
        "current_exp": exp,
        "next_level_exp": MEMBER_LEVELS[2]["min_exp"]
    }


async def add_user_exp(session: AsyncSession, user_id: int, exp_points: int) -> User:
    """
    给用户增加成长值
    通常在订单完成时调用，成长值 = 订单金额
    """
    user = await session.get(User, user_id)
    if not user:
        raise ValueError("User not found")
    
    # 假设User模型有growth_value字段，如果没有默认为0
    current_exp = getattr(user, "growth_value", 0) or 0
    new_exp = current_exp + exp_points
    
    # 更新成长值（如果字段存在）
    if hasattr(user, "growth_value"):
        user.growth_value = new_exp
        await session.commit()
        await session.refresh(user)
    
    return user


async def get_user_member_info(session: AsyncSession, user_id: int) -> dict:
    """获取用户的会员信息"""
    user = await session.get(User, user_id)
    if not user:
        raise ValueError("User not found")
    
    exp = getattr(user, "growth_value", 0) or 0
    level_info = get_level_by_exp(exp)
    
    return {
        "user_id": user.id,
        "nickname": user.nickname,
        **level_info
    }


def calculate_member_price(original_price: Decimal, user_exp: int) -> Decimal:
    """
    根据会员等级计算折扣后价格
    """
    level_info = get_level_by_exp(user_exp)
    discount = Decimal(str(level_info["discount"]))
    return original_price * discount


__all__ = [
    "get_level_by_exp",
    "add_user_exp",
    "get_user_member_info",
    "calculate_member_price",
    "MEMBER_LEVELS",
]
