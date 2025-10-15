from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.catalog import (
    CategoryCreate,
    CategoryRead,
    CategoryUpdate,
    InventoryRead,
    ProductCreate,
    ProductListItem,
    ProductRead,
    ProductUpdate,
)
from app.services.catalog_service import (
    create_category,
    create_product,
    get_inventory_snapshot,
    list_categories,
    list_products,
    update_category,
    update_product,
)
from app.services.recommendation_service import recommend_for_you
from app.services.audit_service import log_action


router = APIRouter(prefix="/catalog", tags=["Catalog"])


def _ensure_admin(user: User) -> None:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")


@router.get("/categories", response_model=list[CategoryRead])
async def categories(session: AsyncSession = Depends(get_db)) -> list[CategoryRead]:
    data = await list_categories(session)
    return [CategoryRead.model_validate(item) for item in data]


@router.get("/recommendations")
async def get_recommendations(
    limit: int = Query(default=10, ge=1, le=50),
    session: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_active_user, use_cache=False),
):
    """
    获取个性化推荐商品
    - 登录用户：基于购买历史和分类偏好推荐
    - 未登录用户：返回热门商品
    """
    user_id = current_user.id if current_user else None
    recommendations = await recommend_for_you(session, user_id, limit)
    return {"recommendations": recommendations}


@router.get("/products", response_model=list[ProductListItem])
async def products(
    search: str | None = None,
    category_id: int | None = None,
    leader_id: int | None = None,
    status: str | None = None,
    session: AsyncSession = Depends(get_db)
) -> list[ProductListItem]:
    """
    获取商品列表，支持搜索和筛选
    - search: 按商品名称搜索
    - category_id: 按分类ID筛选
    - leader_id: 按团长ID筛选
    - status: 按状态筛选 (on/off)
    """
    from sqlalchemy import select, func
    from app.models.catalog import Product as ProductModel, ProductStatus
    
    query = select(ProductModel)
    
    # 搜索条件
    if search:
        query = query.where(ProductModel.name.contains(search))
    
    # 分类筛选
    if category_id is not None:
        query = query.where(ProductModel.category_id == category_id)
    
    # 团长筛选
    if leader_id is not None:
        query = query.where(ProductModel.leader_id == leader_id)
    
    # 状态筛选
    if status:
        try:
            status_enum = ProductStatus(status)
            query = query.where(ProductModel.status == status_enum)
        except ValueError:
            pass  # 忽略无效的状态值
    else:
        # 默认只显示上架商品
        query = query.where(ProductModel.status == ProductStatus.ON)
    
    # 随机排序，避免总是同一个团长的商品靠前
    query = query.order_by(func.random())
    
    result = await session.execute(query)
    products_data = result.scalars().all()
    
    product_ids = [item.id for item in products_data]
    inventories = await get_inventory_snapshot(session, product_ids)
    inventory_map = {inventory.product_id: inventory for inventory in inventories}

    result_list: list[ProductListItem] = []
    for product in products_data:
        product_read = ProductRead.model_validate(product)
        product_schema = ProductListItem(**product_read.model_dump())
        inventory = inventory_map.get(product.id)
        if inventory:
            product_schema.inventory = InventoryRead.model_validate(inventory)
        result_list.append(product_schema)
    return result_list


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category_endpoint(
    payload: CategoryCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> CategoryRead:
    _ensure_admin(current_user)
    category = await create_category(
        session,
        name=payload.name,
        parent_id=payload.parent_id,
        sort=payload.sort,
        is_active=payload.is_active,
    )
    await log_action(
        session,
        actor_id=current_user.id,
        action="category_created",
        entity="category",
        entity_id=category.id,
        payload={"name": category.name},
    )
    return CategoryRead.model_validate(category)


@router.put("/categories/{category_id}", response_model=CategoryRead)
async def update_category_endpoint(
    category_id: int,
    payload: CategoryUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> CategoryRead:
    _ensure_admin(current_user)
    try:
        category = await update_category(
            session,
            category_id,
            name=payload.name,
            parent_id=payload.parent_id,
            sort=payload.sort,
            is_active=payload.is_active,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await log_action(
        session,
        actor_id=current_user.id,
        action="category_updated",
        entity="category",
        entity_id=category.id,
        payload=payload.model_dump(exclude_unset=True),
    )
    return CategoryRead.model_validate(category)


@router.post("/products", response_model=ProductListItem, status_code=status.HTTP_201_CREATED)
async def create_product_endpoint(
    payload: ProductCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> ProductListItem:
    # 允许管理员和团长创建商品
    if current_user.role not in (UserRole.ADMIN, UserRole.LEADER):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin or Leader only")
    
    # 如果是团长创建，自动设置leader_id
    leader_id = None
    if current_user.role == UserRole.LEADER and current_user.leader:
        leader_id = current_user.leader.id
    
    product = await create_product(
        session,
        name=payload.name,
        category_id=payload.category_id,
        leader_id=leader_id,
        cover_url=payload.cover_url,
        price=payload.price,
        group_price=payload.group_price,
        status=payload.status,
        stock=payload.stock,
        low_threshold=payload.low_threshold,
    )
    product_read = ProductRead.model_validate(product)
    inventory = product.inventory
    inventory_schema = (
        InventoryRead.model_validate(inventory) if inventory else None
    )
    await log_action(
        session,
        actor_id=current_user.id,
        action="product_created",
        entity="product",
        entity_id=product.id,
        payload={"name": product.name, "stock": payload.stock},
    )
    return ProductListItem(**product_read.model_dump(), inventory=inventory_schema)


@router.put("/products/{product_id}", response_model=ProductListItem)
async def update_product_endpoint(
    product_id: int,
    payload: ProductUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> ProductListItem:
    # 允许管理员编辑所有商品，团长只能编辑自己的商品
    if current_user.role not in (UserRole.ADMIN, UserRole.LEADER):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin or Leader only")
    
    # 检查商品归属
    from sqlalchemy import select
    from app.models.catalog import Product as ProductModel
    result = await session.execute(select(ProductModel).where(ProductModel.id == product_id))
    existing_product = result.scalar_one_or_none()
    if not existing_product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    
    # 如果是团长，只能编辑自己的商品
    if current_user.role == UserRole.LEADER:
        if not current_user.leader or existing_product.leader_id != current_user.leader.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Can only edit own products")
    
    try:
        product = await update_product(
            session,
            product_id,
            name=payload.name,
            category_id=payload.category_id,
            leader_id=payload.leader_id if current_user.role == UserRole.ADMIN else None,
            cover_url=payload.cover_url,
            price=payload.price,
            group_price=payload.group_price,
            status=payload.status,
            stock=payload.stock,
            low_threshold=payload.low_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    product_read = ProductRead.model_validate(product)
    inventory = product.inventory
    inventory_schema = (
        InventoryRead.model_validate(inventory) if inventory else None
    )
    await log_action(
        session,
        actor_id=current_user.id,
        action="product_updated",
        entity="product",
        entity_id=product.id,
        payload=payload.model_dump(exclude_unset=True),
    )
    return ProductListItem(**product_read.model_dump(), inventory=inventory_schema)
