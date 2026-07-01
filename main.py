from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
from datetime import datetime

from app.helper.model import User, Product, Order, get_db, init_db

# Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="User & Product Management API", lifespan=lifespan)

# Schemas
class UserCreate(BaseModel):
    username: str
    name: str
    email: str
    number: Optional[int] = None
    admin: Optional[int] = None

class UserResponse(UserCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class ProductCreate(BaseModel):
    title: str
    price: int
    quantity: int
    user_id: int

class ProductResponse(ProductCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)

class OrderCreate(BaseModel):
    user_id: int
    product_id: int
    quantity: int = 1

class OrderStatusUpdate(BaseModel):
    status: str

class OrderResponse(BaseModel):
    id: int
    user_id: int
    product_id: int
    quantity: int
    status: str
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

# Dependencies
def get_current_user(db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == 1).first()
    if not user:
        raise HTTPException(status_code=401, detail="کاربر id=1 پیدا نشد")
    return user

def is_admin(user: User):
    return getattr(user, 'admin', 0) in [1, True]

# ==================== User ====================
@app.post("/add_users", response_model=UserResponse)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(
        (User.username == user.username) | (User.email == user.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="نام کاربری یا ایمیل قبلاً ثبت شده")

    db_user = User(**user.dict())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.get("/select_users/{user_id}", response_model=UserResponse)
def get_users(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    if user_id is not None:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="کاربر پیدا نشد")
        return user
    return db.query(User).all()

# ==================== Product ====================
@app.post("/add_products", response_model=ProductResponse)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == product.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر وجود ندارد")

    db_product = Product(**product.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

@app.get("/select_products", response_model=List[ProductResponse])
def get_products(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Product)
    if user_id is not None:
        query = query.filter(Product.user_id == user_id)
    return query.all()

# ==================== Order ====================
@app.post("/add_orders/", response_model=OrderResponse)
def create_user_order(order_data: OrderCreate, db: Session = Depends(get_db)):
    try:
        user = db.query(User).filter(User.id == order_data.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="کاربر یافت نشد")

        product = db.query(Product).filter(Product.id == order_data.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail="محصول یافت نشد")

        if product.user_id != order_data.user_id:
            raise HTTPException(status_code=403, detail="شما فقط می‌توانید محصولات خودتان را سفارش دهید")

        if product.quantity < order_data.quantity:
            raise HTTPException(status_code=400, detail=f"موجودی کافی نیست. موجودی فعلی: {product.quantity}")

        order = Order(
            user_id=order_data.user_id,
            product_id=order_data.product_id,
            status="pending"
        )

        product.quantity -= order_data.quantity

        db.add(order)
        db.commit()
        db.refresh(order)
        return order

    except HTTPException as e:
        raise e
    except Exception as e:
        print("خطا:", str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/orders/", response_model=List[OrderResponse])
def get_user_orders(user_id: int, db: Session = Depends(get_db)):
    return db.query(Order).filter(Order.user_id == user_id).all()

@app.patch("/admin/orders/{order_id}/status", response_model=OrderResponse)
def update_order_status(order_id: int, status_update: OrderStatusUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not is_admin(current_user):
        raise HTTPException(status_code=403, detail="فقط ادمین اجازه تغییر وضعیت دارد")

    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="سفارش یافت نشد")

    if status_update.status not in ["pending", "completed", "cancelled"]:
        raise HTTPException(status_code=400, detail="وضعیت نامعتبر")

    order.status = status_update.status
    db.commit()
    db.refresh(order)
    return order