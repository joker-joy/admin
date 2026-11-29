import json, os, uuid, sys, glob, subprocess, random
from datetime import datetime, date
import xml.etree.ElementTree as ET
import pandas as pd
import requests

from fastapi import (
    FastAPI, Depends, HTTPException, UploadFile, File,
    BackgroundTasks, Body,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, select
from typing import Optional
from pydantic import BaseModel

from deps import get_db, get_current_admin
from database import Base, engine, auto_migrate, SessionLocal
from models import (
    User, PageConfig, LearnData, NovelData, VideoData, GalleryData,
    StarData, StockData, RssFeedData, TestCase,
)

# ---------------- 常量 & 通用工具 ----------------
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
COMPONENTS_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend", "src", "components")
VIEWS_DIR      = os.path.join(os.path.dirname(BASE_DIR), "frontend", "src", "views")
UPLOAD_DIR     = os.path.join(BASE_DIR, "uploads")
STOCK_DIR      = r"D:\Fly\python\robotization\stock"

os.makedirs(UPLOAD_DIR, exist_ok=True)

auto_migrate([User, PageConfig, LearnData, NovelData, VideoData,
              GalleryData, StarData, StockData, RssFeedData, TestCase])
Base.metadata.create_all(bind=engine)

app = FastAPI(title="H5配置中台")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


def ok(data=None, msg=None):
    r = {"code": 0}
    if msg: r["msg"] = msg
    if data is not None: r["data"] = data
    return r


def _get_model(module):
    m = MODELS.get(module)
    if not m: raise HTTPException(404, "模块不存在")
    return m


def _patch(row, req: dict, allowed=None):
    cols = {c.name for c in row.__table__.columns}
    for k, v in req.items():
        if k in cols and (allowed is None or k in allowed):
            setattr(row, k, v)


def _delete_by(db, model, field, value):
    row = db.query(model).filter(field == value).first()
    if row:
        db.delete(row)
        db.commit()


# ---------------- 认证 ----------------
class UserUpdateReq(BaseModel):
    avatar: Optional[str] = None
    role: Optional[str] = None
    bg_image: Optional[str] = None


@app.post("/api/auth/register")
def register(req: dict, db: Session = Depends(get_db)):
    username, password = req.get("username"), req.get("password")
    if not username or not password:
        raise HTTPException(400, "账号和密码不能为空")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(400, "用户名已存在")
    db.add(User(username=username, password=password, role="user"))
    db.commit()
    return ok(msg="注册成功")


@app.post("/api/auth/login")
def login(req: dict, db: Session = Depends(get_db)):
    username, password = req.get("username"), req.get("password")
    if not username or not password:
        raise HTTPException(400, "请输入账号和密码")
    user = db.query(User).filter(User.username == username,
                                 User.password == password).first()
    if not user:
        raise HTTPException(400, "账号或密码错误")
    return ok({"token": f"token:{user.username}:{user.role}", "role": user.role})


# ---------------- 股票仪表盘 ----------------

@app.get("/api/admin/stocks")
def get_stocks(
    keyword: str = "",                       # 模糊搜索，匹配名称或代码；空串=不过滤
    code: Optional[str] = None,              # 传了=历史模式；不传=汇总模式（每 code 取最新一条）
    db: Session = Depends(get_db),           # 数据库会话，由 get_db 注入，请求结束自动关闭
    admin: str = Depends(get_current_admin), # 管理员鉴权，仅触发校验，函数体不用
):
    if code:
        return ok(db.query(StockData).filter(StockData.code == code)
                  .order_by(StockData.id.desc()).all())
    # 汇总模式：每个 code 取最新一条（原主接口）
    subq = db.query(func.max(StockData.id)).group_by(StockData.code).subquery()
    q = db.query(StockData).filter(StockData.id.in_(select(subq.c[0])))
    if keyword:
        q = q.filter(StockData.name.contains(keyword) | StockData.code.contains(keyword))
    return ok(q.order_by(StockData.id.desc()).all())

@app.delete("/api/admin/stocks/{id}")
def delete_stock_record(id: int, db: Session = Depends(get_db),
                        admin: str = Depends(get_current_admin)):
    _delete_by(db, StockData, StockData.id, id)
    return ok(msg="删除成功")

STOCK_REQUIRED = {"名称": "name", "现价": "latest_price", "涨跌幅(%)": "change_pct"}
STOCK_OPTIONAL = {
    "涨跌": "change_amt", "换手(%)": "turnover", "量比": "vol_ratio",
    "振幅(%)": "amplitude", "成交额": "amount",
    "流通市值": "circ_mv", "总市值": "total_mv", "市盈率": "pe",
}

@app.post("/api/admin/fetch-stocks")
def fetch_stocks(db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    files = glob.glob(os.path.join(STOCK_DIR, "*.csv"))
    today = datetime.now().strftime("%Y-%m-%d")

    # Row → tuple 转换，避免 SQLAlchemy Row 与 tuple 哈希不一致
    existing = {tuple(r) for r in db.query(
        StockData.name, StockData.latest_price, StockData.change_pct
    ).all()}

    to_add, skipped = [], 0
    for fp in files:
        try:
            df = pd.read_csv(fp, encoding="utf-8-sig")
        except Exception as e:
            print(f"读取文件失败 {fp}: {e}")
            continue

        df["_code"] = (df["代码"].astype(str).str.split(".").str[0]
                       .str.strip().str.zfill(6))
        df = df.drop_duplicates(subset=["_code"], keep="last")

        for _, row in df.iterrows():
            fields = {"code": str(row["_code"])}
            for cn, en in STOCK_REQUIRED.items():
                fields[en] = str(row[cn]).strip()
            for cn, en in STOCK_OPTIONAL.items():
                fields[en] = str(row.get(cn, "")).strip()

            key = (fields["name"], fields["latest_price"], fields["change_pct"])
            if key in existing:
                skipped += 1
                continue
            existing.add(key)
            to_add.append(StockData(**fields, record_date=today))

    if to_add:
        db.add_all(to_add)
        db.commit()
    return ok(msg=f"同步完成！新增 {len(to_add)} 条，跳过重复 {skipped} 条。")


# ---------------- 测试用例 ----------------
@app.get("/api/admin/test/case_list")
def get_case_list(db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    return ok([
        {"case_id": r.id, "case_name": r.case_name,
         "steps": json.loads(r.steps_json) if r.steps_json else [],
         "created_at": r.created_at}
        for r in db.query(TestCase).order_by(TestCase.id.desc()).all()
    ])


@app.post("/api/admin/test/case")
def create_test_case(req: dict, db: Session = Depends(get_db),
                     admin: str = Depends(get_current_admin)):
    db.add(TestCase(
        case_name=req.get("case_name"),
        steps_json=json.dumps(req.get("steps", []), ensure_ascii=False),
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    ))
    db.commit()
    return ok(msg="保存成功")


@app.put("/api/admin/test/case/{case_id}")
def update_test_case(case_id: int, req: dict, db: Session = Depends(get_db),
                     admin: str = Depends(get_current_admin)):
    row = db.query(TestCase).filter(TestCase.id == case_id).first()
    if not row:
        raise HTTPException(404, "用例不存在")
    row.case_name = req.get("case_name", row.case_name)
    row.steps_json = json.dumps(req.get("steps", []), ensure_ascii=False)
    db.commit()
    return ok(msg="更新成功")


@app.delete("/api/admin/test/case/{case_id}")
def delete_test_case(case_id: int, db: Session = Depends(get_db),
                     admin: str = Depends(get_current_admin)):
    _delete_by(db, TestCase, TestCase.id, case_id)
    return ok(msg="删除成功")


@app.post("/api/admin/test/run_case")
def run_test_case(req: dict, background_tasks: BackgroundTasks,
                  admin: str = Depends(get_current_admin)):
    print(f"🚀 正在准备执行用例 ID: {req.get('case_id')}")
    return ok(msg="任务已提交运行")


# ---------------- 页面配置 ----------------
@app.get("/api/admin/configs")
def list_configs(keyword: Optional[str] = None, status: Optional[str] = None,
                 db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    q = db.query(PageConfig)
    if keyword: q = q.filter(PageConfig.title.contains(keyword))
    if status and status != "全部状态": q = q.filter(PageConfig.status == status)
    return ok(q.order_by(PageConfig.updated_at.desc()).all())


@app.post("/api/admin/configs")
def create_config(req: dict, db: Session = Depends(get_db),
                  admin: str = Depends(get_current_admin)):
    page_key, title = req.get("page_key"), req.get("title")
    if not page_key or not title:
        raise HTTPException(400, "页面标识和标题不能为空")
    if db.query(PageConfig).filter(PageConfig.page_key == page_key).first():
        raise HTTPException(400, "页面标识已存在")
    db.add(PageConfig(
        page_key=page_key, title=title,
        category=req.get("category", "业务数据"),
        config_json=req.get("config_json", "{}"),
        status=req.get("status", "已启用"),
    ))
    db.commit()
    return ok()


@app.put("/api/admin/configs/{page_key}")
def update_config(page_key: str, req: dict, db: Session = Depends(get_db),
                  admin: str = Depends(get_current_admin)):
    r = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
    if not r:
        raise HTTPException(404, "数据不存在")
    # 白名单，等价于原代码 4 个 if
    _patch(r, req, allowed=("title", "category", "config_json", "status"))
    db.commit()
    return ok()


@app.delete("/api/admin/configs/{page_key}")
def delete_config(page_key: str, db: Session = Depends(get_db),
                  admin: str = Depends(get_current_admin)):
    _delete_by(db, PageConfig, PageConfig.page_key, page_key)
    return ok()



# ---------------- 低代码组装 ----------------
@app.get("/api/admin/assemble/generated_list")
def get_generated_pages(path: str, ext: str = ".vue",
                        admin: str = Depends(get_current_admin)):
    files = glob.glob(os.path.join(path, "**", f"*{ext}"), recursive=True)
    return ok([os.path.basename(f).replace(ext, "") for f in files])


@app.get("/api/admin/assemble/get_detail/{page_key}")
def get_assembled_detail(page_key: str, db: Session = Depends(get_db),
                         admin: str = Depends(get_current_admin)):
    config = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
    if not config:
        raise HTTPException(404, "未找到该页面的配置数据")
    return ok({"config_json": config.config_json})


@app.delete("/api/admin/assemble/delete_file/{page_key}")
def delete_generated_page(
    page_key: str,
    db: Session = Depends(get_db),
    admin: str = Depends(get_current_admin),
):
    fp = os.path.join(COMPONENTS_DIR, f"{page_key}.vue")
    if not os.path.exists(fp):
        raise HTTPException(404, "文件不存在")

    os.remove(fp)                                     # ① 删文件
    _delete_by(db, PageConfig, PageConfig.page_key, page_key)  # ② 删库记录
    return ok(msg="文件已删除")


def _json_to_html_string(items):
    html = ""
    for item in items:
        comp = item.get("component") or item.get("type")
        if not comp:
            continue
        props_str = ""
        props = item.get("props", {})   # 保留原样：若 "props": null 会崩
        for k, v in props.items():
            if isinstance(v, bool):
                if v: props_str += f" {k}"
            elif isinstance(v, str):
                props_str += f' {k}="{v}"'
            else:
                props_str += f' :{k}="{json.dumps(v)}"'
        html += f"    <{comp}{props_str}"
        if "children" in item and isinstance(item["children"], list):
            html += ">\n"
            html += _json_to_html_string(item["children"])
            html += f"    </{comp}>\n"
        elif item.get("text"):
            html += f">{item['text']}</{comp}>\n"
        else:
            html += " />\n"
    return html


@app.post("/api/admin/assemble/generate_vue")
def generate_vue_file(payload: dict = Body(...), db: Session = Depends(get_db),
                      admin: str = Depends(get_current_admin)):
    page_key = payload.get("page_key")
    json_str = payload.get("json_data")
    ext = (payload.get("ext") or ".vue").lower()
    if ext not in (".vue", ".html"):
        raise HTTPException(400, "ext 仅支持 .vue 或 .html")
    if not page_key:
        raise HTTPException(400, "页面标识不能为空")

    # json_str 为 None/空/非法 → json.loads 抛异常 → 400（与原代码一致）
    try:
        parsed_data = json.loads(json_str)
    except Exception:
        raise HTTPException(400, "json_data 不是合法的 JSON 字符串")
    if not isinstance(parsed_data, list):
        raise HTTPException(400, "json_data 必须是 JSON 数组")

    flat_data = []
    for item in parsed_data:
        if isinstance(item, list):
            flat_data.extend(item)
        else:
            flat_data.append(item)
    flat_data = [x for x in flat_data if isinstance(x, dict)]

    final_json_str = json.dumps(flat_data, ensure_ascii=False, indent=2)
    html_code = _json_to_html_string(flat_data)

    template_name = "H5.vue" if ext == ".vue" else "index.html"
    template_file = os.path.join(VIEWS_DIR, template_name)
    if not os.path.exists(template_file):
        raise HTTPException(500, f"模板文件不存在: frontend/src/views/{template_name}")
    try:
        with open(template_file, "r", encoding="utf-8") as f:
            template = f.read()
    except Exception as e:
        raise HTTPException(500, f"读取模板失败: {str(e)}")

    if "    <!-- __COMPONENTS__ -->" in template:
        vue_code = template.replace("    <!-- __COMPONENTS__ -->", html_code)
    elif "<!-- __COMPONENTS__ -->" in template:
        vue_code = template.replace("<!-- __COMPONENTS__ -->", html_code)
    else:
        raise HTTPException(500, f"模板 {template_name} 中缺少占位符 <!-- __COMPONENTS__ -->")

    os.makedirs(COMPONENTS_DIR, exist_ok=True)
    file_path = os.path.join(COMPONENTS_DIR, f"{page_key}{ext}")
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(vue_code)
    except Exception as e:
        raise HTTPException(500, f"写入文件失败: {str(e)}")

    try:
        existing = db.query(PageConfig).filter(PageConfig.page_key == page_key).first()
        if existing:
            existing.config_json = final_json_str
            existing.status = "已启用"
        else:
            db.add(PageConfig(
                page_key=page_key, title=f"组装页面_{page_key}",
                category="业务数据", status="已启用",
                config_json=final_json_str,
            ))
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"保存配置失败: {str(e)}")

    return ok(msg=f"源码已更新到 components/{page_key}{ext}！")


# ---------------- RSS 抓取 ----------------
def fetch_ithome_rss():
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
            link  = item.findtext("link")  or ""
            pub_date = item.findtext("pubDate") or ""
            if not title or not link:
                continue
            if not db.query(RssFeedData).filter(RssFeedData.content == link).first():
                db.add(RssFeedData(
                    name=title.strip(), content=link.strip(),
                    pub_date=pub_date.strip(), status="开",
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
    f = os.path.join(BASE_DIR, "last_fetch.txt")
    today = str(date.today())
    if os.path.exists(f) and open(f).read().strip() == today:
        raise HTTPException(400, "今天已经获取过了")

    count, err = fetch_ithome_rss()
    if err:
        raise HTTPException(500, f"获取失败：{err}")

    open(f, "w").write(today)
    return ok(msg=f"获取成功，新增 {count} 条")


# ---------------- 前台公开 API ----------------
@app.get("/api/public/config/{page_key}")
def get_public_config(page_key: str, db: Session = Depends(get_db)):
    r = db.query(PageConfig).filter(PageConfig.page_key == page_key,
                                    PageConfig.status == "已启用").first()
    if not r:
        raise HTTPException(404, "页面不存在或未启用")
    return ok({"title": r.title, "config_json": r.config_json})


@app.get("/api/admin/assemble/preview_html", response_class=HTMLResponse)
def preview_html(path: str):
    if not os.path.exists(path):
        raise HTTPException(404, "文件不存在")
    if not path.endswith(".html"):
        raise HTTPException(400, "只能预览 HTML 文件")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# ---------------- 通用数据管理 ----------------
MODELS = {
    "learn": LearnData, "novel": NovelData, "video": VideoData,
    "gallery": GalleryData, "star": StarData, "rss": RssFeedData,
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


def _enrich_star(item: dict, star, db: Session):
    """与原代码 list_data 内联逻辑逐行等价。"""
    all_gallery_ids = set()
    if getattr(star, "gallery_ids", ""):
        for gid in star.gallery_ids.split(','):
            if gid.strip():
                all_gallery_ids.add(int(gid.strip()))   # 非数字照样 ValueError → 500

    for g in db.query(GalleryData).all():
        g_star_ids = getattr(g, "star_ids", "")
        if g_star_ids and str(star.id) in g_star_ids.split(','):
            all_gallery_ids.add(g.id)

    all_images = []
    for gid in all_gallery_ids:
        gallery = db.query(GalleryData).filter(GalleryData.id == gid).first()
        if gallery and gallery.content:
            imgs = gallery.content.replace('\n', ',').replace('\r', ',').split(',')
            for img in imgs:
                if img.strip():
                    all_images.append(img.strip())

    item["star_avatar"] = random.choice(all_images) if all_images else ""
    item["star_images"] = all_images
    item["star_avatar_index"] = all_images.index(item["star_avatar"]) if all_images else 0

    works = []
    all_video_ids = set()
    if getattr(star, "video_ids", ""):
        for vid in star.video_ids.split(','):
            if vid.strip():
                all_video_ids.add(int(vid.strip()))

    for v in db.query(VideoData).all():
        v_star_ids = getattr(v, "star_ids", "")
        if v_star_ids and str(star.id) in v_star_ids.split(','):
            all_video_ids.add(v.id)

    for vid in all_video_ids:
        video = db.query(VideoData).filter(VideoData.id == vid).first()
        if video:
            works.append(video.name)
    item["star_works"] = "、".join(works)


@app.get("/api/admin/data/{module}/options")
def get_data_options(module: str, db: Session = Depends(get_db),
                     admin: str = Depends(get_current_admin)):
    model = _get_model(module)
    return ok([{"id": r.id, "name": r.name} for r in db.query(model).all()])


@app.get("/api/admin/data/{module}")
def list_data(module: str, keyword: str = "", status: str = "",
              db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    model = _get_model(module)
    q = db.query(model)
    if keyword: q = q.filter(model.name.contains(keyword))
    if status and status != "全部": q = q.filter(model.status == status)

    res = []
    for r in q.order_by(desc(model.created_at)).all():
        item = {
            "id": r.id, "name": r.name, "content": r.content, "status": r.status,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
            "video_ids":   getattr(r, "video_ids", ""),
            "star_ids":    getattr(r, "star_ids", ""),
            "gallery_ids": getattr(r, "gallery_ids", ""),
            "title":          getattr(r, "title", ""),
            "detail_content": getattr(r, "detail_content", ""),
            "detail_date":    getattr(r, "detail_date", ""),
        }
        if module == "star":
            _enrich_star(item, r, db)
        res.append(item)
    return ok(res)


@app.post("/api/admin/data/{module}")
def create_data(module: str, req: GenericDataReq, db: Session = Depends(get_db),
                admin: str = Depends(get_current_admin)):
    model = _get_model(module)
    cols = {c.name for c in model.__table__.columns}
    data = {k: v for k, v in req.dict(exclude_unset=True).items() if k in cols}
    db.add(model(**data))
    db.commit()
    return ok()


@app.put("/api/admin/data/{module}/{id}")
def update_data(module: str, id: int, req: GenericDataReq,
                db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    model = _get_model(module)
    row = db.query(model).filter(model.id == id).first()
    if not row:
        raise HTTPException(404, "不存在")
    _patch(row, req.dict(exclude_unset=True))
    db.commit()
    return ok()


@app.delete("/api/admin/data/{module}/{id}")
def delete_data(module: str, id: int, db: Session = Depends(get_db),
                admin: str = Depends(get_current_admin)):
    model = _get_model(module)
    _delete_by(db, model, model.id, id)
    return ok()


# ---------------- 自动化任务 ----------------
@app.post("/api/admin/automation/run")
def run_automation(payload: dict, background_tasks: BackgroundTasks):
    work_dir = payload.get("work_dir")

    if work_dir:
        command = payload.get("command") or ""
        if not command:
            raise HTTPException(400, "执行指令不能为空")
        if not os.path.isdir(work_dir):
            raise HTTPException(400, f"工作目录不存在: {work_dir}")
        title = f"AUTOMATION_CMD_{payload.get('task_id') or os.path.basename(work_dir)}"

        def _run():
            subprocess.Popen(
                f'start "{title}" cmd /k "cd /d "{work_dir}" && {command}"',
                shell=True,
            )
        background_tasks.add_task(_run)
        return ok(msg="命令任务已发送至独立窗口运行")

    script_path = payload.get("script_path")
    if not script_path or not os.path.exists(script_path):
        raise HTTPException(400, "Python 脚本路径不存在或错误")
    args = payload.get("args", "")
    title = f"AUTOMATION_{script_path}"
    python_exe = r"d:\Python\python.exe"

    def _run_py():
        arg_str = f" {args}" if args else ""
        subprocess.Popen(
            f'start "{title}" cmd /k ""{python_exe}" "{script_path}"{arg_str} & pause"',
            cwd=os.path.dirname(script_path), shell=True,
        )
    background_tasks.add_task(_run_py)
    return ok(msg="Python 任务已发送至独立窗口运行")


@app.post("/api/admin/automation/stop")
def stop_automation(payload: dict):
    work_dir = payload.get("work_dir")
    if work_dir:
        title = f"AUTOMATION_CMD_{payload.get('task_id') or os.path.basename(work_dir)}"
    else:
        script_path = payload.get("script_path")
        if not script_path:
            raise HTTPException(400, "缺少 script_path 或 work_dir")
        title = f"AUTOMATION_{script_path}"

    subprocess.Popen(
        f'taskkill /F /T /FI "WINDOWTITLE eq {title}"',
        shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return ok(msg="已发送停止指令")


# ---------------- 账号管理 ----------------
@app.get("/api/admin/users")
def list_users(db: Session = Depends(get_db), admin: str = Depends(get_current_admin)):
    return ok(db.query(User).order_by(User.created_at.desc()).all())


@app.put("/api/admin/users/{user_id}")
def update_user(user_id: int, req: UserUpdateReq, db: Session = Depends(get_db),
                admin: str = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "用户不存在")
    if req.role == "user" and user.username == admin:
        raise HTTPException(400, "不能取消自己的管理员权限")
    _patch(user, req.dict(exclude_none=True))
    db.commit()
    return ok(msg="更新成功")


@app.delete("/api/admin/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db),
                admin: str = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return ok(msg="删除成功")
    if user.username == admin:
        raise HTTPException(400, "不能删除当前登录的自己")
    db.delete(user)
    db.commit()
    return ok(msg="删除成功")


# ---------------- 启动 ----------------
@app.on_event("startup")
def init_data():
    try:
        next(get_db()).close()
        print("✅ 数据库连接正常")
    except Exception as e:
        print(f"❌ [系统] 数据库连接失败: {e}")