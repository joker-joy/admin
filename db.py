import sqlite3

# 连接你的数据库
conn = sqlite3.connect('app.db')
cursor = conn.cursor()

try:
    # 执行原生的 DROP TABLE 语句，这会把表连根拔起
    cursor.execute("DROP TABLE IF EXISTS rss_feed_data;")
    conn.commit()
    print("✅ 表 rss_feed_data 已彻底删除！")
except Exception as e:
    print(f"❌ 删除失败: {e}")
finally:
    conn.close()