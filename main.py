from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager

from app.helper.model import User, Product, get_db, init_db

# ==================== Lifespan (جایگزین on_event) ====================
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()          # ایجاد جدول‌ها موقع startup
    yield
    # اگر چیزی برای shutdown داشتی اینجا بذار

app = FastAPI(
    title="User & Product Management API",
    lifespan=lifespan
)

# ==================== Schemas (نسخه جدید Pydantic) ====================
class UserBase(BaseModel):
    username: str
    name: str
    email: str
    number: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class UserCreate(UserBase):
    pass


class UserResponse(UserBase):
    id: int


class ProductBase(BaseModel):
    title: str
    price: int
    quantity: int

    model_config = ConfigDict(from_attributes=True)


class ProductCreate(ProductBase):
    user_id: int


class ProductResponse(ProductBase):
    id: int
    user_id: int


# ==================== User Endpoints ====================

@app.post("/users", response_model=UserResponse)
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


@app.get("/users", response_model=List[UserResponse])
@app.get("/users/{user_id}", response_model=UserResponse)
def get_users(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    if user_id is not None:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="کاربر پیدا نشد")
        return user
    return db.query(User).all()


# ==================== Product Endpoints ====================

@app.post("/products", response_model=ProductResponse)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == product.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر مورد نظر وجود ندارد")

    db_product = Product(**product.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@app.get("/products", response_model=List[ProductResponse])
def get_products(user_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Product)
    if user_id is not None:
        query = query.filter(Product.user_id == user_id)
    return query.all()