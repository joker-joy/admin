import json, os, uuid, sys
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from deps import get_db, get_current_admin
from database import Base, engine, auto_migrate, SessionLocal 
from models import User, PageConfig, LearnData, NovelData, VideoData, GalleryData, StarData, StockData, RssFeedData 
from sqlalchemy import desc


# 每次启动时，先自动补全缺失的字段，然后建表
auto_migrate([User, PageConfig, LearnData, NovelData, VideoData, GalleryData, StarData, StockData, RssFeedData])
Base.metadata.create_all(bind=engine)

app = FastAPI(title="H5配置中台")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

class UserUpdateReq(BaseModel):
    avatar: Optional[str] = None
    role: Optional[str] = None
    bg_image: Optional[str] = None

# ---------------- 认证模块 ----------------
@app.post("/api/auth/register")
def register(req: dict, db: Session = Depends(get_db)):
    username = req.get("username")
    password = req.get("password")
    if not username or not password:
        raise HTTPException(400, "账号和密码不能为空")
        
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(400, "用户名已存在")
    db.add(User(username=username, password=password, role="user"))
    db.commit()
    return {"code": 0, "msg": "注册成功"}

@app.post("/api/auth/login")
def login(req: dict, db: Session = Depends(get_db)):
    username = req.get("username")
    password = req.get("password")
    if not username or not password:
        raise HTTPException(400, "请输入账号和密码")
        
    user = db.query(User).filter(User.username == username, User.password == password).first()
    if not user: raise HTTPException(400, "账号或密码错误")
    return {"code": 0, "data": {"token": f"token:{user.username}:{user.role}", "role": user.role}}



# ---------------- 后台 Page 管理模块 ----------------
@app.get("/api/admin/configs")
def list_configs(keyword: Optional[str] = None, status: Optional[str] = None, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    q = db.query(PageConfig)
    if keyword: q = q.filter(PageConfig.title.contains(keyword))
    if status and status != "全部状态": q = q.filter(PageConfig.status == status)
    return {"code": 0, "data": q.order_by(PageConfig.updated_at.desc()).all()}

@app.post("/api/admin/configs")
def create_config(req: dict, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    page_key = req.get("page_key")
    title = req.get("title")
    if not page_key or not title:
        raise HTTPException(400, "页面标识和标题不能为空")
        
    if db.query(PageConfig).filter(PageConfig.page_key == page_key).first():
        raise HTTPException(400, "页面标识已存在")
        
    db.add(PageConfig(
        page_key=page_key, 
        title=title, 
        category=req.get("category", "业务数据"), 
        config_json=req.get("config_json", "{}"), 
        status=req.get("status", "已启用")
    ))
    db.commit()
    return {"code": 0}

@app.put("/api/admin/configs/{page_key}")
def update_config(page_key: str, req: dict, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    r = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
    if not r: raise HTTPException(404, "数据不存在")
    
    # 手写更新，有哪个字段就更新哪个
    if "title" in req: r.title = req["title"]
    if "category" in req: r.category = req["category"]
    if "config_json" in req: r.config_json = req["config_json"]
    if "status" in req: r.status = req["status"]
    
    db.commit()
    return {"code": 0}

@app.delete("/api/admin/configs/{page_key}")
def delete_config(page_key: str, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    r = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
    if r: db.delete(r); db.commit()
    return {"code": 0}

@app.post("/api/admin/upload")
async def upload(file: UploadFile = File(...), admin: str = Depends(get_current_admin)):
    ext = os.path.splitext(file.filename)[1] or ".png"
    name = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOAD_DIR, name), "wb") as f: f.write(await file.read())
    return {"code": 0, "data": {"url": f"/uploads/{name}"}}



import glob

@app.get("/api/admin/assemble/generated_list")
def get_generated_pages(path: str, ext: str = ".vue", admin: str = Depends(get_current_admin)):
    # 核心就这一行：递归扫描所有子文件夹
    files = glob.glob(os.path.join(path, '**', f'*{ext}'), recursive=True)
    
    # 提取文件名返回
    return {"code": 0, "data": [os.path.basename(f).replace(ext, "") for f in files]}


# ==================== 低代码编辑与删除接口 ====================

# 1. 获取单个页面的 JSON 数据（用于点“编辑配置”时回显到画布）
@app.get("/api/admin/assemble/get_detail/{page_key}")
def get_assembled_detail(page_key: str, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    config = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
    if not config:
        raise HTTPException(404, "未找到该页面的配置数据")
    return {"code": 0, "data": {"config_json": config.config_json}}

# 2. 删除生成的 .vue 文件
@app.delete("/api/admin/assemble/delete_file/{page_key}")
def delete_generated_page(page_key: str, admin: str = Depends(get_current_admin)):
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) 
    file_path = os.path.join(base_dir, "frontend", "src", "components", f"{page_key}.vue")
    if os.path.exists(file_path):
        os.remove(file_path)
        return {"code": 0, "msg": "文件已删除"}
    raise HTTPException(404, "文件不存在")

# ===========================================================

from fastapi import Body
TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")

# 👇 这是用于把 JSON 递归翻译成原生 HTML 源码的函数，必须放在接口上面
def json_to_html_string(items):
    html = ""
    for item in items:
        comp_name = item.get("component") or item.get("type")
        if not comp_name:
            continue
            
        # 转换属性 (props)
        props_str = ""
        props = item.get("props", {})
        for k, v in props.items():
            if isinstance(v, bool):
                if v: props_str += f" {k}"
            elif isinstance(v, str):
                props_str += f' {k}="{v}"'
            else:
                props_str += f' :{k}="{json.dumps(v)}"'

        # 开始拼装标签
        html += f"    <{comp_name}{props_str}"
        
        # 处理嵌套子组件
        if "children" in item and isinstance(item["children"], list):
            html += ">\n"
            html += json_to_html_string(item["children"])
            html += f"    </{comp_name}>\n"
        # 处理文本
        elif item.get("text"):
            html += f">{item['text']}</{comp_name}>\n"
        else:
            html += " />\n"
            
    return html


@app.post("/api/admin/assemble/generate_vue")
def generate_vue_file(payload: dict = Body(...), db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    page_key = payload.get("page_key")
    json_str = payload.get("json_data")
    # 兼容 .vue / .html，默认 .vue（旧调用不传 ext 行为不变）
    ext = (payload.get("ext") or ".vue").lower()
    if ext not in (".vue", ".html"):
        raise HTTPException(400, "ext 仅支持 .vue 或 .html")

    if not page_key:
        raise HTTPException(400, "页面标识不能为空")

    # 1. 解析 JSON
    try:
        parsed_data = json.loads(json_str)
    except Exception:
        raise HTTPException(400, "json_data 不是合法的 JSON 字符串")
    if not isinstance(parsed_data, list):
        raise HTTPException(400, "json_data 必须是 JSON 数组")

    # 2. 展平 + 过滤非 dict 项
    flat_data = []
    for item in parsed_data:
        if isinstance(item, list):
            flat_data.extend(item)
        else:
            flat_data.append(item)
    flat_data = [x for x in flat_data if isinstance(x, dict)]

    final_json_str = json.dumps(flat_data, ensure_ascii=False, indent=2)
    html_code = json_to_html_string(flat_data)

    # 3. 读模板：.vue -> views/H5.vue，.html -> views/index.html
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_map = {".vue": "H5.vue", ".html": "index.html"}
    template_file = os.path.join(base_dir, "frontend", "src", "views", template_map[ext])

    if not os.path.exists(template_file):
        raise HTTPException(500, f"模板文件不存在: frontend/src/views/{template_map[ext]}")
    try:
        with open(template_file, "r", encoding="utf-8") as f:
            template = f.read()
    except Exception as e:
        raise HTTPException(500, f"读取模板失败: {str(e)}")

    # 4. 替换占位符（兼容有/无 4 空格缩进）
    if "    <!-- __COMPONENTS__ -->" in template:
        vue_code = template.replace("    <!-- __COMPONENTS__ -->", html_code)
    elif "<!-- __COMPONENTS__ -->" in template:
        vue_code = template.replace("<!-- __COMPONENTS__ -->", html_code)
    else:
        raise HTTPException(500, f"模板 {template_map[ext]} 中缺少占位符 <!-- __COMPONENTS__ -->")

    # 5. 先写文件，成功后再入库
    target_dir = os.path.join(base_dir, "frontend", "src", "components")
    os.makedirs(target_dir, exist_ok=True)
    file_path = os.path.join(target_dir, f"{page_key}{ext}")

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(vue_code)
    except Exception as e:
        raise HTTPException(500, f"写入文件失败: {str(e)}")

    # 6. 入库（upsert，行为与原逻辑一致）
    try:
        existing = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
        if existing:
            existing.config_json = final_json_str
            existing.status = "已启用"
        else:
            db.add(PageConfig(
                page_key=page_key,
                title=f"组装页面_{page_key}",
                category="业务数据",
                status="已启用",
                config_json=final_json_str
            ))
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"保存配置失败: {str(e)}")

    return {"code": 0, "msg": f"源码已更新到 components/{page_key}{ext}！"}


def fetch_ithome_rss():
    """返回 (新增数, 错误信息)；成功时 error 为 None"""
    url = "https://www.ithome.com/rss/"
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
    except Exception as e:
        return 0, f"请求或解析失败: {e}"

    db = SessionLocal()
    count = 0
    try:
        for item in root.findall(".//item"):
            title = item.findtext("title") or ""
            link = item.findtext("link") or ""
            pub_date = item.findtext("pubDate") or ""

            if not title or not link:
                continue

            if not db.query(RssFeedData).filter(RssFeedData.content == link).first():
                db.add(RssFeedData(
                    name=title.strip(),
                    content=link.strip(),
                    pub_date=pub_date.strip(),
                    status="开",
                ))
                count += 1

        db.commit()
        return count, None
    except Exception as e:
        db.rollback()
        return 0, f"写库失败: {e}"
    finally:
        db.close()


@app.post("/api/admin/rss/fetch-now")
def fetch_rss_now(admin: str = Depends(get_current_admin)):
    from datetime import date
    f = os.path.join(os.path.dirname(__file__), "last_fetch.txt")
    today = str(date.today())
    if os.path.exists(f) and open(f).read().strip() == today:
        raise HTTPException(400, "今天已经获取过了")

    count, err = fetch_ithome_rss()
    if err:
        raise HTTPException(500, f"获取失败：{err}")   # ← 失败不写日期，明天/重试还能来

    open(f, "w").write(today)
    return {"code": 0, "msg": f"获取成功，新增 {count} 条"}



# ---------------- 仪表盘 (股票数据) ----------------
@app.get("/api/admin/dashboard/stocks")
def get_dashboard_stocks(keyword: str = "", db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    from sqlalchemy import func, select
    subq = db.query(func.max(StockData.id)).group_by(StockData.code).subquery()
    q = db.query(StockData).filter(StockData.id.in_(select(subq.c[0])))
    if keyword:
        q = q.filter(StockData.name.contains(keyword) | StockData.code.contains(keyword))
    
    rows = q.order_by(StockData.id.desc()).all()
    return {"code": 0, "data": rows}

@app.get("/api/admin/dashboard/stocks/{code}/history")
def get_stock_history(code: str, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    rows = db.query(StockData).filter(StockData.code == code).order_by(StockData.id.desc()).all()
    return {"code": 0, "data": rows}

@app.delete("/api/admin/dashboard/stocks/{id}")
def delete_stock_record(id: int, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    row = db.query(StockData).filter(StockData.id == id).first()
    if row:
        db.delete(row)
        db.commit()
    return {"code": 0, "msg": "删除成功"}

import pandas as pd

@app.post("/api/admin/dashboard/fetch-stocks")
def fetch_stocks(db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    import glob
    import pandas as pd
    from datetime import datetime

    csv_files = glob.glob(r"D:\Fly\python\robotization\stock\*.csv")
    saved_count = 0
    skip_count = 0
    today_str = datetime.now().strftime("%Y-%m-%d")

    for file_path in csv_files:
        try:
            df = pd.read_csv(file_path, encoding='utf-8-sig')
        except Exception as e:
            print(f"读取文件失败 {file_path}: {e}")
            continue

        # 【核心修复 1】统一清洗代码格式（补齐6位）
        df['_clean_code'] = df['代码'].astype(str).str.split('.').str[0].str.strip().str.zfill(6)
        
        # 【核心修复 2】防止同花顺单页内出现重复行（如同页出现 2727 和 002727）
        df = df.drop_duplicates(subset=['_clean_code'], keep='last')

        for _, row in df.iterrows():
            clean_code = str(row['_clean_code'])
            
            # 提取名称、现价、涨跌幅，并严格使用 .strip() 去除可能存在的空格
            name_val         = str(row['名称']).strip()
            latest_price_val = str(row['现价']).strip()
            change_pct_val   = str(row['涨跌幅(%)']).strip()

            # 【核心修复 3】按你说的：名称 + 最新价 + 涨跌幅去重
            existing = db.query(StockData).filter(
                StockData.name == name_val,
                StockData.latest_price == latest_price_val,
                StockData.change_pct == change_pct_val
            ).first()
            
            if existing:
                skip_count += 1
                continue  # 存在完全一样的数据，直接跳过不写

            # 不存在则插入
            db.add(StockData(
                code=clean_code,
                name=name_val,
                latest_price=latest_price_val,
                change_pct=change_pct_val,
                change_amt=str(row.get('涨跌', '')).strip(),
                turnover=str(row.get('换手(%)', '')).strip(),
                vol_ratio=str(row.get('量比', '')).strip(),
                amplitude=str(row.get('振幅(%)', '')).strip(),
                amount=str(row.get('成交额', '')).strip(),
                circ_mv=str(row.get('流通市值', '')).strip(),
                total_mv=str(row.get('总市值', '')).strip(),
                pe=str(row.get('市盈率', '')).strip(),
                record_date=today_str
            ))
            saved_count += 1
            
    db.commit()
    return {"code": 0, "msg": f"同步完成！新增 {saved_count} 条，跳过重复 {skip_count} 条。"}


# ---------------- 前台公开 API (H5) ----------------
@app.get("/api/public/config/{page_key}")
def get_public_config(page_key: str, db: Session = Depends(get_db)):
    r = db.query(PageConfig).filter(PageConfig.page_key == page_key, PageConfig.status == "已启用").first()
    if not r: raise HTTPException(404, "页面不存在或未启用")
    return {"code": 0, "data": {"title": r.title, "config_json": r.config_json}}

from fastapi.responses import HTMLResponse

@app.get("/api/admin/assemble/preview_html", response_class=HTMLResponse)
def preview_html(path: str):
    if not os.path.exists(path):
        raise HTTPException(404, "文件不存在")
    if not path.endswith(".html"):
        raise HTTPException(400, "只能预览 HTML 文件")
        
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # 直接返回 HTML 内容，浏览器就能像看网页一样看它了
    return content



# ====== 通用数据管理接口 (学习、小说、影视、图库、明星) ======
MODELS = {
    "learn": LearnData, "novel": NovelData, "video": VideoData, 
    "gallery": GalleryData, "star": StarData,
    "rss": RssFeedData 
}

class GenericDataReq(BaseModel):
    name: str
    content: str
    status: str = "开"
    video_ids: Optional[str] = None
    star_ids: Optional[str] = None
    gallery_ids: Optional[str] = None
    title: Optional[str] = None
    detail_content: Optional[str] = None
    detail_date: Optional[str] = None

# 1. 获取下拉选项（务必放在 /{module} 的最前面）
@app.get("/api/admin/data/{module}/options")
def get_data_options(module: str, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    model = MODELS.get(module)
    if not model: raise HTTPException(404, "模块不存在")
    rows = db.query(model).all()
    return {"code": 0, "data": [{"id": r.id, "name": r.name} for r in rows]}

# 2. 获取列表
@app.get("/api/admin/data/{module}")
def list_data(module: str, keyword: str = "", status: str = "", db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    import random
    model = MODELS.get(module)
    if not model: raise HTTPException(404, "模块不存在")
    q = db.query(model)
    if keyword: q = q.filter(model.name.contains(keyword))
    if status and status != "全部": q = q.filter(model.status == status)
    
    rows = q.order_by(desc(model.created_at)).all()
    res = []
    for r in rows:
        item = {
            "id": r.id, "name": r.name, "content": r.content, "status": r.status,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
            "video_ids": getattr(r, "video_ids", ""), 
            "star_ids": getattr(r, "star_ids", ""), 
            "gallery_ids": getattr(r, "gallery_ids", ""),
            "title": getattr(r, "title", ""),
            "detail_content": getattr(r, "detail_content", ""),
            "detail_date": getattr(r, "detail_date", "")
        }
        
        if module == "star":
            all_gallery_ids = set()
            if item["gallery_ids"]:
                for gid in item["gallery_ids"].split(','):
                    if gid.strip(): all_gallery_ids.add(int(gid.strip()))
                    
            galleries = db.query(GalleryData).all()
            for g in galleries:
                g_star_ids = getattr(g, "star_ids", "")
                if g_star_ids and str(r.id) in g_star_ids.split(','):
                    all_gallery_ids.add(g.id)

            all_images = []
            for gid in all_gallery_ids:
                gallery = db.query(GalleryData).filter(GalleryData.id == gid).first()
                if gallery and gallery.content:
                    imgs = gallery.content.replace('\n', ',').replace('\r', ',').split(',')
                    for img in imgs:
                        if img.strip(): all_images.append(img.strip())

            item["star_avatar"] = random.choice(all_images) if all_images else ""
            item["star_images"] = all_images
            item["star_avatar_index"] = all_images.index(item["star_avatar"]) if all_images else 0
            
            works = []
            all_video_ids = set()
            if item["video_ids"]:
                for vid in item["video_ids"].split(','):
                    if vid.strip(): all_video_ids.add(int(vid.strip()))
            videos = db.query(VideoData).all()
            for v in videos:
                v_star_ids = getattr(v, "star_ids", "")
                if v_star_ids and str(r.id) in v_star_ids.split(','):
                    all_video_ids.add(v.id)
                    
            for vid in all_video_ids:
                video = db.query(VideoData).filter(VideoData.id == vid).first()
                if video: works.append(video.name)
            item["star_works"] = "、".join(works)
            
        res.append(item)
    return {"code": 0, "data": res}

# 3. 新增数据
@app.post("/api/admin/data/{module}")
def create_data(module: str, req: GenericDataReq, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    model = MODELS.get(module)
    if not model: raise HTTPException(404, "模块不存在")
    
    # 只提取模型里实际存在的字段，防止学习/小说因为没有关联字段而报错
    valid_keys = [c.name for c in model.__table__.columns]
    data_dict = {k: v for k, v in req.dict(exclude_unset=True).items() if k in valid_keys}
    
    data = model(**data_dict)
    db.add(data)
    db.commit()
    return {"code": 0}

# 4. 修改数据
@app.put("/api/admin/data/{module}/{id}")
def update_data(module: str, id: int, req: GenericDataReq, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    model = MODELS.get(module)
    row = db.query(model).filter(model.id == id).first()
    if not row: raise HTTPException(404, "不存在")
    
    valid_keys = [c.name for c in model.__table__.columns]
    for k, v in req.dict(exclude_unset=True).items():
        if k in valid_keys:
            setattr(row, k, v)
            
    db.commit()
    return {"code": 0}

# 5. 删除数据
@app.delete("/api/admin/data/{module}/{id}")
def delete_data(module: str, id: int, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    model = MODELS.get(module)
    row = db.query(model).filter(model.id == id).first()
    if row: 
        db.delete(row)
        db.commit()
    return {"code": 0}


import subprocess
from fastapi import BackgroundTasks

# 自动化
# @app.post("/api/admin/automation/run")
# def run_automation(payload: dict, background_tasks: BackgroundTasks):
#     script_path = payload.get("script_path")
#     args = payload.get("args", "")
    
#     if not script_path or not os.path.exists(script_path):
#         raise HTTPException(400, "脚本路径不存在或配置错误")

#     def execute_script():
#         python_exe = r"d:\Python\python.exe"
#         arg_str = f" {args}" if args else ""
        
#         # 【核心改动】给这个窗口强行命名，名字包含唯一的路径，方便后续精准找到它
#         window_title = f"AUTOMATION_{script_path}"
        
#         # 使用 start 启动，把窗口标题传进去
#         cmd_cmd = f'start "{window_title}" cmd /k ""{python_exe}" "{script_path}"{arg_str} & pause"'
        
#         print(f"🚀 [自动化] 正在拉起黑框: {window_title}")
#         try:
#             subprocess.Popen(cmd_cmd, cwd=os.path.dirname(script_path), shell=True)
#         except Exception as e:
#             print(f"❌ [自动化] 执行报错: {str(e)}")

#     background_tasks.add_task(execute_script)
#     return {"code": 0, "msg": "任务已发送至独立窗口运行"}

@app.post("/api/admin/automation/run")
def run_automation(payload: dict, background_tasks: BackgroundTasks):
    work_dir = payload.get("work_dir")
    
    # 1. 命令行任务（统一使用 CMD 运行）
    if work_dir:
        command = payload.get("command") or ""
        task_id = payload.get("task_id") or os.path.basename(work_dir)
        
        if not command:
            raise HTTPException(400, "执行指令不能为空")
        if not os.path.isdir(work_dir):
            raise HTTPException(400, f"工作目录不存在: {work_dir}")

        window_title = f"AUTOMATION_CMD_{task_id}"
        def execute():
            cmd_cmd = f'start "{window_title}" cmd /k "cd /d "{work_dir}" && {command}"'
            subprocess.Popen(cmd_cmd, shell=True)

        background_tasks.add_task(execute)
        return {"code": 0, "msg": "命令任务已发送至独立窗口运行"}

    # 2. Python 任务（原有逻辑完全不变）
    script_path = payload.get("script_path")
    args = payload.get("args", "")
    if not script_path or not os.path.exists(script_path):
        raise HTTPException(400, "Python 脚本路径不存在或错误")

    def execute():
        python_exe = r"d:\Python\python.exe"
        arg_str = f" {args}" if args else ""
        window_title = f"AUTOMATION_{script_path}"
        cmd_cmd = f'start "{window_title}" cmd /k ""{python_exe}" "{script_path}"{arg_str} & pause"'
        subprocess.Popen(cmd_cmd, cwd=os.path.dirname(script_path), shell=True)

    background_tasks.add_task(execute)
    return {"code": 0, "msg": "Python 任务已发送至独立窗口运行"}


@app.post("/api/admin/automation/stop")
def stop_automation(payload: dict):
    work_dir = payload.get("work_dir")
    if work_dir:
        # 关命令任务
        task_id = payload.get("task_id") or os.path.basename(work_dir)
        window_title = f"AUTOMATION_CMD_{task_id}"
    else:
        # 关 Python 任务
        script_path = payload.get("script_path")
        if not script_path:
            raise HTTPException(400, "缺少 script_path 或 work_dir")
        window_title = f"AUTOMATION_{script_path}"

    subprocess.Popen(f'taskkill /F /T /FI "WINDOWTITLE eq {window_title}"', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {"code": 0, "msg": "已发送停止指令"}




# @app.post("/api/admin/automation/stop")
# def stop_automation(payload: dict):
#     script_path = payload.get("script_path")
#     if not script_path:
#         raise HTTPException(400, "路径错误")
        
#     # 【核心改动】精准找到那个特定标题的窗口并杀掉它（等同于你点了X）
#     window_title = f"AUTOMATION_{script_path}"
#     kill_cmd = f'taskkill /F /T /FI "WINDOWTITLE eq {window_title}"'
    
#     print(f"🛑 [自动化] 正在关闭黑框: {window_title}")
#     try:
#         subprocess.Popen(kill_cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
#         return {"code": 0, "msg": "已发送停止指令"}
#     except Exception as e:
#         raise HTTPException(500, f"停止失败: {str(e)}")



# ---------------- 账号管理模块 ----------------
@app.get("/api/admin/users")
def list_users(db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return {"code": 0, "data": users}

@app.put("/api/admin/users/{user_id}")
def update_user(user_id: int, req: UserUpdateReq, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user: raise HTTPException(404, "用户不存在")  
    if req.avatar is not None: user.avatar = req.avatar
    if getattr(req, 'bg_image', None) is not None: user.bg_image = req.bg_image
    if req.role is not None:
        if user.username == admin and req.role == "user":
            raise HTTPException(400, "不能取消自己的管理员权限")
        user.role = req.role
    db.commit()
    return {"code": 0, "msg": "更新成功"}

@app.delete("/api/admin/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        if user.username == admin: raise HTTPException(400, "不能删除当前登录的自己")
        db.delete(user); db.commit()
    return {"code": 0, "msg": "删除成功"}


# ---------------- 初始化数据 ----------------
@app.on_event("startup")
def init_data():
    try:
        db = next(get_db())
        db.close()
        print(" 数据库连接正常")
    except Exception as e:
        print(f"❌ [系统] 数据库连接失败: {e}")



