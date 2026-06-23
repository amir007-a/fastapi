from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import sqlite3

app = FastAPI(
    title="User Management API"
)

# اتصال به دیتابیس
conn = sqlite3.connect(
    "users.db",
    check_same_thread=False
)

cursor = conn.cursor()

# ساخت جدول
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    username TEXT NOT NULL
)
""")


conn.commit()


# مدل افزودن کاربر
class User(BaseModel):
    name: str
    email: str
    username: str

# مدل ویرایش کاربر
class UpdateUser(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None


# افزودن کاربر
@app.post("/users")
def create_user(user: User):

    cursor.execute(
        """
        INSERT INTO users(name, email, username)
        VALUES (?, ?, ?)
        """,
        (user.name, user.email, user.username)
    )

    conn.commit()

    return {
        "message": "کاربر با موفقیت ذخیره شد"
    }


# نمایش کاربران
@app.get("/users")
def get_users(user_id: Optional[int] = None):

    if user_id is not None:

        cursor.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        )

        row = cursor.fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="کاربر پیدا نشد"
            )

        return {
            "id": row[0],
            "name": row[1],
            "email": row[2],
            "username": row[3]
        }

    cursor.execute("SELECT * FROM users")

    rows = cursor.fetchall()

    users = []

    for row in rows:
        users.append({
            "id": row[0],
            "name": row[1],
            "email": row[2],
            "username": row[3]
        })

    return users


# ویرایش کاربر
@app.put("/users/{user_id}")
def update_user(user_id: int, user: UpdateUser):

    cursor.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    )

    current_user = cursor.fetchone()

    if current_user is None:
        raise HTTPException(
            status_code=404,
            detail="کاربر پیدا نشد"
        )

    new_name = (
        user.name
        if user.name is not None
        else current_user[1]
    )

    new_email = (
        user.email
        if user.email is not None
        else current_user[2]
    )

    cursor.execute(
        """
        UPDATE users
        SET name = ?, email = ?
        WHERE id = ?
        """,
        (new_name, new_email, user_id)
    )

    conn.commit()

    return {
        "message": "کاربر بروزرسانی شد"
    }


# حذف کاربر
@app.delete("/users/{user_id}")
def delete_user(user_id: int):

    cursor.execute(
        "DELETE FROM users WHERE id = ?",
        (user_id,)
    )

    conn.commit()

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="کاربر پیدا نشد"
        )

    return {
        "message": "کاربر حذف شد"
    }