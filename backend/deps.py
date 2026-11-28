from fastapi import Header, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def get_current_admin(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("token:"):
        raise HTTPException(status_code=401, detail={"msg": "未登录或凭证失效"})
    parts = authorization.replace("token:", "").split(":")
    if len(parts) < 2 or parts[1] != "admin":
        raise HTTPException(status_code=403, detail={"msg": "无管理员权限"})
    return parts[0]
