"""列出SQLite数据库中的所有表"""
import sqlite3

# 连接到SQLite数据库
db_path = "E:\\university\\数据库研讨\\backend\\dev.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 列出所有表
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

print("数据库中的表：")
for table in tables:
    print(f"  - {table[0]}")

conn.close()
