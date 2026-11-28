# from database import SessionLocal
# from sqlalchemy import text

# db = SessionLocal()
# try:
#     cols = db.execute(text("PRAGMA table_info(rss_feed_data);")).fetchall()
#     for c in cols:
#         # cid, name, type, notnull, dflt_value, pk
#         print(f"{c[1]:20s} {c[2]:15s} notnull={c[3]} default={c[4]} pk={c[5]}")
# finally:
#     db.close()


from database import SessionLocal
from models import RssFeedData

db = SessionLocal()
try:
    # 1. 查总条数
    total = db.query(RssFeedData).count()
    print(f"📊 表 rss_feed_data 总共有 {total} 条数据。\n")

    # 2. 查最新 10 条看看内容
    if total > 0:
        print("📝 最新 10 条数据如下：")
        rows = db.query(RssFeedData).order_by(RssFeedData.id.desc()).limit(10).all()
        for r in rows:
            print(f"[{r.id}] {r.name}")
            print(f"     链接: {r.content}")
            print(f"     时间: {r.pub_date} | 状态: {r.status} | 抓取于: {r.created_at}")
    else:
        print("❌ 表里没有任何数据。")
finally:
    db.close()
# from database import SessionLocal
# from sqlalchemy import text

# def rebuild_rss_table():
#     db = SessionLocal()
#     try:
#         print("⏳ 开始重建 rss_feed_data 表...")
        
#         # 1. 创建全新且结构正确的表
#         db.execute(text("""
#             CREATE TABLE rss_feed_data_new (
#                 id INTEGER PRIMARY KEY AUTOINCREMENT,
#                 name VARCHAR(255) NOT NULL,
#                 content VARCHAR(500) NOT NULL UNIQUE,
#                 pub_date VARCHAR(100),
#                 status VARCHAR(10) DEFAULT '开',
#                 created_at DATETIME
#             );
#         """))
        
#         # 2. 将旧表中的有效数据搬运到新表（排除 link 和 title）
#         # 注意：如果之前有因为 link 字段报错没插进去的数据，这里不管它，只搬已存在的
#         db.execute(text("""
#             INSERT OR IGNORE INTO rss_feed_data_new (id, name, content, pub_date, status, created_at)
#             SELECT id, name, content, pub_date, status, created_at FROM rss_feed_data;
#         """))
        
#         # 3. 删除旧表
#         db.execute(text("DROP TABLE rss_feed_data;"))
        
#         # 4. 将新表重命名为正式表名
#         db.execute(text("ALTER TABLE rss_feed_data_new RENAME TO rss_feed_data;"))
        
#         db.commit()
#         print("✅ 表结构重建成功！已彻底删除 link 和 title 字段。")
        
#     except Exception as e:
#         db.rollback()
#         print(f"❌ 重建表失败: {e}")
#     finally:
#         db.close()

# if __name__ == "__main__":
#     rebuild_rss_table()