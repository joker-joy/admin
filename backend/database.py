from sqlalchemy import create_engine, inspect, text, event
from sqlalchemy.orm import declarative_base, sessionmaker
# 只管数据库连接、建表、自动加字段、SQLite优化


DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- 核心优化：自动补全字段 + 释放连接 ---
def auto_migrate(model_classes):
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    with engine.begin() as conn:
        for model in model_classes:
            table_name = model.__tablename__
            if table_name not in existing_tables:
                continue
            existing_columns = [col['name'] for col in inspector.get_columns(table_name)]
            for column in model.__table__.columns:
                col_name = column.name
                if col_name not in existing_columns:
                    col_type = column.type.compile(engine.dialect)
                                        # 直接拼接 SQL，不带默认值，彻底避开函数对象转字符串导致的报错
                    sql = f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"
                    print(f"🚀 自动补充字段: {table_name}.{col_name}")
                    conn.execute(text(sql))

# --- 核心优化：监听连接池，防止强行拔插头锁死 ---
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    # 开启 WAL 模式，允许读写并发，防止文件锁
    cursor.execute("PRAGMA journal_mode=WAL") 
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()

@event.listens_for(engine, "close")
def release_dbapi_connection(dbapi_connection, connection_record):
    # 确保连接关闭时彻底释放
    dbapi_connection.close()