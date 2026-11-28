
## 启动

### 后端
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py



前端
bash
cd frontend
npm install
npm run dev
前端：http://localhost:5173

使用
PC 后台：http://localhost:5173/login
默认账号 admin / admin123

新增页面：点「+ 新增页面」，输入 page_key（如 home）

编辑 config_json，保存

预览 H5：http://localhost:5173/h5/home

config_json 示例
json
{
  "banner": { "image": "/uploads/xxx.jpg" },
  "sections": [
    { "type": "text", "content": "欢迎使用" },
    { "type": "image", "src": "/uploads/yyy.png" }
  ]
}
数据备份
复制 backend/app.db 即可；删掉重跑后端会自动重建（默认管理员会再次创建）。
""")

print("\n✅ 项目骨架生成完成！")
print("下一步：")
print(" 1. cd backend && pip install -r requirements.txt && python run.py")
print(" 2. cd frontend && npm install && npm run dev")
print(" 3. 浏览器打开 http://localhost:5173/login (admin / admin123)")

