"""Prototype shop: catalog + the user's own formulations, cart, demo checkout (no payment), orders."""
import secrets
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import get_current_user, get_owned, log_audit_event
from app.api.serializers import formulation_card, order as serialize_order
from app.core.errors import BadRequestException, ConflictException, NotFoundException
from app.db.session import get_db

router = APIRouter(tags=["shop"])
FREE_DELIVERY_ABOVE = 499.0
DELIVERY_FEE = 40.0


class AddItem(BaseModel):
    formulation_id: uuid.UUID
    quantity: int = Field(default=1, ge=1, le=20)


class UpdateItem(BaseModel):
    quantity: int = Field(ge=1, le=20)


class Address(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^[6-9]\d{9}$")
    address_line: str = Field(min_length=5, max_length=300)
    city: str = Field(min_length=2, max_length=80)
    state: str = Field(min_length=2, max_length=80)
    pin_code: str = Field(pattern=r"^[1-9][0-9]{5}$")


class CheckoutRequest(BaseModel):
    shipping_address: Address


async def _purchasable(db: AsyncSession, formulation_id, user: models.User) -> models.ProductFormulation:
    f = await db.get(models.ProductFormulation, formulation_id)
    if not f or not (f.is_catalog or str(f.owner_user_id) == str(user.id)):
        raise NotFoundException("Product", formulation_id)
    return f


async def _cart(db: AsyncSession, user: models.User) -> models.Cart:
    cart = (await db.execute(select(models.Cart).where(models.Cart.user_id == user.id))).scalar_one_or_none()
    if not cart:
        cart = models.Cart(user_id=user.id)
        db.add(cart)
        await db.flush()
    return cart


async def _cart_view(db: AsyncSession, cart: models.Cart):
    rows = (await db.execute(
        select(models.CartItem, models.ProductFormulation, models.ProductCategory)
        .join(models.ProductFormulation, models.CartItem.formulation_id == models.ProductFormulation.id)
        .join(models.ProductCategory, models.ProductFormulation.category_id == models.ProductCategory.id)
        .where(models.CartItem.cart_id == cart.id).order_by(models.CartItem.created_at)
    )).all()
    items = []
    subtotal = 0.0
    for ci, f, cat in rows:
        line = float(f.cost_per_pack_inr) * ci.quantity
        subtotal += line
        items.append({"id": str(ci.id), "quantity": ci.quantity, "line_total": round(line, 2), "product": formulation_card(f, cat)})
    subtotal = round(subtotal, 2)
    fee = 0.0 if subtotal == 0 or subtotal >= FREE_DELIVERY_ABOVE else DELIVERY_FEE
    return {"items": items, "subtotal": subtotal, "delivery_fee": fee, "total": round(subtotal + fee, 2),
            "free_delivery_above": FREE_DELIVERY_ABOVE, "count": sum(i["quantity"] for i in items)}


@router.get("/shop/products")
async def products(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(models.ProductFormulation, models.ProductCategory)
        .join(models.ProductCategory, models.ProductFormulation.category_id == models.ProductCategory.id)
        .where(or_(models.ProductFormulation.is_catalog.is_(True), models.ProductFormulation.owner_user_id == current_user.id))
        .order_by(models.ProductFormulation.is_catalog.desc(), desc(models.ProductFormulation.created_at)).limit(60)
    )).all()
    return [formulation_card(f, c) for f, c in rows]


@router.get("/cart")
async def get_cart(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    cart = await _cart(db, current_user)
    await db.commit()
    return await _cart_view(db, cart)


@router.post("/cart/items", status_code=status.HTTP_201_CREATED)
async def add_item(payload: AddItem, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await _purchasable(db, payload.formulation_id, current_user)
    cart = await _cart(db, current_user)
    ci = (await db.execute(select(models.CartItem).where(models.CartItem.cart_id == cart.id,
                                                         models.CartItem.formulation_id == payload.formulation_id))).scalar_one_or_none()
    if ci:
        ci.quantity = min(20, ci.quantity + payload.quantity)
    else:
        db.add(models.CartItem(cart_id=cart.id, formulation_id=payload.formulation_id, quantity=payload.quantity))
    await db.commit()
    return await _cart_view(db, cart)


@router.patch("/cart/items/{item_id}")
async def update_item(item_id: uuid.UUID, payload: UpdateItem, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    cart = await _cart(db, current_user)
    ci = await db.get(models.CartItem, item_id)
    if not ci or ci.cart_id != cart.id:
        raise NotFoundException("Cart item", item_id)
    ci.quantity = payload.quantity
    await db.commit()
    return await _cart_view(db, cart)


@router.delete("/cart/items/{item_id}")
async def remove_item(item_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    cart = await _cart(db, current_user)
    ci = await db.get(models.CartItem, item_id)
    if not ci or ci.cart_id != cart.id:
        raise NotFoundException("Cart item", item_id)
    await db.delete(ci)
    await db.commit()
    return await _cart_view(db, cart)


@router.post("/checkout", status_code=status.HTTP_201_CREATED)
async def checkout(payload: CheckoutRequest, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    cart = await _cart(db, current_user)
    view = await _cart_view(db, cart)
    if not view["items"]:
        raise BadRequestException("EMPTY_CART", "Your cart is empty.")
    now = datetime.now(timezone.utc)
    o = models.Order(order_number=f"NAI-{now:%Y%m}-{secrets.token_hex(3).upper()}", user_id=current_user.id, status="confirmed",
                     subtotal=view["subtotal"], delivery_fee=view["delivery_fee"], total=view["total"],
                     shipping_address=payload.shipping_address.model_dump(), payment_mode="demo_sandbox", is_prototype=True)
    db.add(o)
    await db.flush()
    for it in view["items"]:
        p = it["product"]
        db.add(models.OrderItem(order_id=o.id, formulation_id=uuid.UUID(p["id"]), product_name=(p["name"].get("en") or p["code"])[:255],
                                unit_price=p["cost_per_pack_inr"], quantity=it["quantity"], total_price=it["line_total"]))
    db.add(models.OrderStatusEvent(order_id=o.id, status="confirmed", note="Demo order placed. No payment taken."))
    for ci in (await db.execute(select(models.CartItem).where(models.CartItem.cart_id == cart.id))).scalars().all():
        await db.delete(ci)
    await log_audit_event(db, current_user.id, "order_placed", "orders", str(o.id), {"total": view["total"]}, commit=False)
    await db.commit()
    return await _order_view(db, o)


async def _order_view(db: AsyncSession, o: models.Order):
    items = (await db.execute(select(models.OrderItem).where(models.OrderItem.order_id == o.id))).scalars().all()
    events = (await db.execute(select(models.OrderStatusEvent).where(models.OrderStatusEvent.order_id == o.id)
                               .order_by(models.OrderStatusEvent.created_at))).scalars().all()
    return serialize_order(o, items, events)


@router.get("/orders")
async def list_orders(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    orders = (await db.execute(select(models.Order).where(models.Order.user_id == current_user.id).order_by(desc(models.Order.created_at)))).scalars().all()
    return [await _order_view(db, o) for o in orders]


@router.get("/orders/{order_id}")
async def get_order(order_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _order_view(db, await get_owned(db, models.Order, order_id, current_user, "Order"))


@router.post("/orders/{order_id}/cancel")
async def cancel_order(order_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    o = await get_owned(db, models.Order, order_id, current_user, "Order")
    if o.status in ("shipped", "delivered", "cancelled"):
        raise ConflictException(f"This order can no longer be cancelled ({o.status}).")
    o.status = "cancelled"
    db.add(models.OrderStatusEvent(order_id=o.id, status="cancelled", note="Cancelled by customer."))
    await db.commit()
    return await _order_view(db, o)

