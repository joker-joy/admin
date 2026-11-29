from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    role = Column(String(20), default="user")
    avatar = Column(String(255), default="https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png")
    bg_image = Column(String(500), nullable=True) 
    created_at = Column(DateTime, default=datetime.now)

class PageConfig(Base):
    __tablename__ = "page_config"
    id = Column(Integer, primary_key=True, index=True)
    page_key = Column(String(100), unique=True, nullable=False)
    title = Column(String(200), default="")
    category = Column(String(50), default="业务数据")
    config_json = Column(Text, default="{}")
    status = Column(String(20), default="已启用")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

class LearnData(Base):
    __tablename__ = "learn_data"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    content = Column(Text)
    status = Column(String(10), default="开")
    created_at = Column(DateTime, default=datetime.now)
    title = Column(String(200), default="")        # 标题
    detail_content = Column(Text, default="")      # 详情内容
    detail_date = Column(String(50), default="")   # 详情日期

class NovelData(Base):
    __tablename__ = "novel_data"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    content = Column(Text)
    status = Column(String(10), default="开")
    created_at = Column(DateTime, default=datetime.now)

# 影视、图库、明星 统一拥有三个关联字段
class VideoData(Base):
    __tablename__ = "video_data"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    content = Column(Text)
    status = Column(String(10), default="开")
    created_at = Column(DateTime, default=datetime.now)
    video_ids = Column(String(255), default="") 
    star_ids = Column(String(255), default="")
    gallery_ids = Column(String(255), default="")

class GalleryData(Base):
    __tablename__ = "gallery_data"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    content = Column(Text)
    status = Column(String(10), default="开")
    created_at = Column(DateTime, default=datetime.now)
    video_ids = Column(String(255), default="")
    star_ids = Column(String(255), default="")
    gallery_ids = Column(String(255), default="")

class StarData(Base):
    __tablename__ = "star_data"
    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    content = Column(Text)
    status = Column(String(10), default="开")
    created_at = Column(DateTime, default=datetime.now)
    video_ids = Column(String(255), default="")
    star_ids = Column(String(255), default="")
    gallery_ids = Column(String(255), default="")


class StockData(Base):
    __tablename__ = "stock_data"
    id = Column(Integer, primary_key=True)
    code = Column(String(20), index=True)      # 代码
    name = Column(String(50))                  # 名称
    latest_price = Column(String(20))          # 最新价
    change_pct = Column(String(20))            # 涨跌幅
    change_amt = Column(String(20))            # 涨跌额
    volume = Column(String(50))                # 成交量
    amount = Column(String(50))                # 成交额
    amplitude = Column(String(20))             # 振幅
    high = Column(String(20))                  # 最高
    low = Column(String(20))                   # 最低
    open = Column(String(20))                  # 今开
    prev_close = Column(String(20))            # 昨收
    vol_ratio = Column(String(20))             # 量比
    turnover = Column(String(20))              # 换手率
    pe = Column(String(20))                    # 市盈率-动态
    pb = Column(String(20))                    # 市净率
    total_mv = Column(String(50))              # 总市值
    circ_mv = Column(String(50))               # 流通市值
    change_60d = Column(String(20))            # 60日涨跌幅
    change_ytd = Column(String(20))            # 年初至今涨跌幅
    record_date = Column(String(20), default=datetime.now().strftime("%Y-%m-%d")) # 记录日期
    created_at = Column(DateTime, default=datetime.now)


class RssFeedData(Base):
    __tablename__ = "rss_feed_data"
    id = Column(Integer, primary_key=True, index=True) 
    name = Column(String(255), nullable=False)       
    content = Column(String(500), nullable=False, unique=True) 
    pub_date = Column(String(100))
    status = Column(String(10), default="开")
    created_at = Column(DateTime, default=datetime.now())

class TestCase(Base):
    __tablename__ = "test_cases"
    id = Column(Integer, primary_key=True, autoincrement=True)
    case_name = Column(String(100), nullable=False, comment="用例名称")
    # 直接把前端传的 steps 数组转成 JSON 存进 Text 里
    steps_json = Column(Text, nullable=False, comment="步骤JSON数据")
    created_at = Column(String(50), comment="创建时间")