# -*- coding: utf-8 -*-
"""
数据分析智能体 · Streamlit 版
------------------------------------------------------------
对话式数据分析小助手：内置 12 份故意「脏」的示例数据，用大白话说需求，
它负责概览、去重、缺失、异常、词频、情感、自动选图、相关性、一键清洗、
多表对比与合并，并给出对应的 pandas 代码。

数据全部在本地用固定随机种子生成，结果可复现；不依赖任何外部接口。
"""

import math
import re
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

try:  # 有 jieba 就用它分词，没有则退化为最大正向匹配
    import jieba

    HAS_JIEBA = True
except Exception:  # pragma: no cover
    HAS_JIEBA = False

st.set_page_config(
    page_title="数据分析智能体",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------
# 皮肤：把 Streamlit 的默认外观压成深色卡片风（与纯前端版一致）
# ------------------------------------------------------------
SKIN = """
<style>
:root{
  --bg:#0b1220; --panel:#121d33; --panel2:#16233b; --sunk:#0f1a2c;
  --line:#22344f; --text:#e6edf7; --muted:#8fa1bd;
  --accent:#4f8cff; --accent-soft:rgba(79,140,255,.12);
}
.stApp{
  background:
    radial-gradient(1100px 520px at 12% -12%, #16263f 0%, rgba(22,38,63,0) 62%),
    linear-gradient(180deg,#101b2f 0%,#0d1728 100%);
  color:var(--text);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
}
[data-testid="stHeader"]{background:transparent;height:auto;min-height:2.75rem;}
[data-testid="stDecoration"],[data-testid="stStatusWidget"],#MainMenu,footer{display:none !important;}
/* toolbar 不能整体 display:none，否则里面的「展开侧栏」按钮会变成 0 尺寸点不到 */
[data-testid="stToolbar"]{display:flex !important;background:transparent !important;}
[data-testid="toolbarItem"]{display:none !important;}
[data-testid="stHeaderActionElements"],h1 a,h2 a,h3 a,h4 a{display:none !important;}
/* 侧栏始终展开（和原版一致）：收起后会找不到展开入口，所以干脆不给收起 */
[data-testid="stSidebarCollapseButton"]{display:none !important;}
/* 万一处于收起状态，左上角才出现可点的展开按钮（展开时不许留空壳） */
[data-testid="stExpandSidebarButton"],[data-testid="stSidebarCollapsedControl"]{display:none !important;}
body:has([data-testid="stSidebar"][data-collapsed="true"]) [data-testid="stExpandSidebarButton"],
body:has([data-testid="stSidebar"][data-collapsed="true"]) [data-testid="stSidebarCollapsedControl"]{
  display:flex !important;position:fixed !important;
  top:10px !important;left:12px !important;
  width:36px !important;height:36px !important;
  align-items:center !important;justify-content:center !important;
  background:rgba(79,140,255,.20) !important;
  border:1px solid #2c4870 !important;border-radius:10px !important;
  z-index:1000000 !important;cursor:pointer;backdrop-filter:blur(6px);
}
body:has([data-testid="stSidebar"][data-collapsed="true"]) [data-testid="stExpandSidebarButton"]:hover,
body:has([data-testid="stSidebar"][data-collapsed="true"]) [data-testid="stSidebarCollapsedControl"]:hover{
  background:rgba(79,140,255,.34) !important;border-color:var(--accent) !important;
}
body:has([data-testid="stSidebar"][data-collapsed="true"]) [data-testid="stExpandSidebarButton"] svg,
body:has([data-testid="stSidebar"][data-collapsed="true"]) [data-testid="stSidebarCollapsedControl"] svg{
  fill:#cfe0ff !important;color:#cfe0ff !important;width:18px !important;height:18px !important;
}
[data-testid="stMainBlockContainer"]{max-width:1120px;padding-top:2.5rem;padding-bottom:8rem;}
::-webkit-scrollbar{width:10px;height:10px;}
::-webkit-scrollbar-thumb{background:#2a3d5c;border-radius:6px;}
::-webkit-scrollbar-track{background:transparent;}

/* 标题层级 */
h1,h2,h3,h4{color:#eaf2ff;letter-spacing:.2px;}
h1{font-size:22px;} h2{font-size:18px;} h3{font-size:16px;margin-bottom:.25rem;}
p,li,span{color:var(--text);}

/* 侧栏 */
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#101b2f 0%,#0b1424 100%);
  border-right:1px solid var(--line);
}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.3rem;}
[data-testid="stSidebar"] hr{border-color:var(--line);margin:.7rem 0;}
[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{height:.6rem !important;min-height:0 !important;padding:0 !important;}
[data-testid="stSidebar"] p{font-size:12px;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
[data-testid="stSidebar"] small{font-size:11px;color:var(--muted);line-height:1.45;}

/* 侧栏数据集：每个勾选项 = 一张卡片 */
[data-testid="stSidebar"] [data-testid="stCheckbox"]{
  background:var(--panel);border:1px solid var(--line);border-radius:10px;
  padding:6px 9px 5px;margin:0 0 6px;transition:border-color .16s,background .16s,transform .16s;
}
[data-testid="stSidebar"] [data-testid="stCheckbox"]:hover{
  border-color:#35507a;background:var(--panel2);transform:translateX(2px);
}
[data-testid="stSidebar"] [data-testid="stCheckbox"]:has(input:checked){
  border-color:rgba(79,140,255,.78);background:rgba(79,140,255,.10);
}
[data-testid="stSidebar"] [data-testid="stCheckbox"] label{align-items:flex-start;gap:9px;}
[data-testid="stSidebar"] [data-testid="stCheckbox"] p{
  font-size:12.5px;line-height:1.35;margin:0;color:#dbe6f5;
}
[data-testid="stSidebar"] [data-testid="stCheckbox"] p + p{
  font-size:10.5px;color:var(--muted);margin-top:2px;
  font-variant-numeric:tabular-nums;
}

/* 按钮 */
.stButton>button,[data-testid="stFormSubmitButton"]>button,
[data-testid="stFileUploader"] button{
  background:var(--panel2);border:1px solid var(--line);color:#cfe0ff;
  border-radius:8px;font-size:12.5px;padding:.34rem .68rem;font-weight:400;
  transition:border-color .15s,background .15s,color .15s;
}
.stButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover{
  border-color:var(--accent);background:rgba(79,140,255,.16);color:#fff;
}
.stButton>button:disabled{opacity:.42;}
.stButton>button p{
  white-space:normal !important;overflow:visible !important;
  text-overflow:clip !important;font-size:12.5px;line-height:1.3;
}
.stButton>button[kind="primary"],[data-testid="stBaseButton-primary"]{
  background:linear-gradient(135deg,#3f7bf0,#2c5ed4) !important;
  border:1px solid rgba(79,140,255,.85) !important;color:#fff !important;
  box-shadow:0 4px 14px rgba(40,100,220,.26);
}
.stButton>button[kind="primary"]:hover,[data-testid="stBaseButton-primary"]:hover{
  background:linear-gradient(135deg,#4f8cff,#3a6fe0) !important;
}

/* 聊天气泡 */
[data-testid="stChatMessage"]{
  background:var(--panel);border:1px solid var(--line);border-radius:12px;
  padding:13px 15px;margin-bottom:10px;
  box-shadow:0 6px 18px rgba(0,0,0,.16);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){
  background:linear-gradient(135deg,#2a5bb8,#1f4691);border-color:#2c4870;
  box-shadow:0 6px 18px rgba(20,50,110,.28);
}
[data-testid="stChatMessageAvatarUser"]{background:rgba(255,255,255,.15) !important;border:none !important;}
[data-testid="stChatMessageAvatarAssistant"]{background:linear-gradient(135deg,rgba(79,140,255,.32),rgba(46,230,168,.18)) !important;}
[data-testid="stChatMessage"] p{line-height:1.72;font-size:13.6px;}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p{margin-bottom:.62rem;}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p:last-child{margin-bottom:0;}

/* 指标卡 */
[data-testid="stMetric"]{
  background:var(--sunk);border:1px solid var(--line);border-radius:10px;
  padding:10px 12px;
}
[data-testid="stMetricLabel"] p{font-size:11px !important;color:var(--muted) !important;letter-spacing:.3px;}
[data-testid="stMetricValue"]{font-size:23px !important;color:#eaf2ff !important;line-height:1.25;}
[data-testid="stMetricValue"]>div{font-size:23px !important;}

/* 表格 */
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:8px;overflow:hidden;}
[data-testid="stDataFrame"] [role="columnheader"]{background:#132038 !important;}

/* 提示条 */
[data-testid="stAlert"]{
  background:var(--accent-soft);border:1px solid rgba(79,140,255,.34);
  border-radius:8px;color:#cfe0ff;
}
[data-testid="stAlert"] p{font-size:12.8px;color:#cfe0ff;}
[data-testid="stAlert"] svg{fill:#6ea6ff;}

/* 折叠代码块 */
[data-testid="stExpander"] details{
  background:var(--sunk);border:1px solid var(--line);border-radius:8px;
}
[data-testid="stExpander"] summary{color:#9fb4d4;font-size:12.5px;padding:.35rem .1rem;}
[data-testid="stExpander"] summary:hover{color:#cfe0ff;}
[data-testid="stExpander"] summary p{font-size:12.5px;}
[data-testid="stCode"] pre,pre{
  background:#0b1424 !important;border:1px solid var(--line) !important;
  border-radius:8px !important;font-size:12px !important;
}
code,[data-testid="stCode"]{font-family:ui-monospace,SFMono-Regular,Consolas,monospace !important;}
[data-testid="stMarkdownContainer"] code{
  background:rgba(79,140,255,.14) !important;color:#9dc2ff !important;
  padding:1px 6px;border-radius:4px;font-size:11.8px !important;border:none;
}

/* 视图切换：胶囊 */
[data-testid="stRadio"] div[role="radiogroup"]{
  display:inline-flex;gap:4px;background:var(--sunk);
  border:1px solid var(--line);border-radius:10px;padding:4px;
}
[data-testid="stRadio"] div[role="radiogroup"] label{
  border-radius:7px;padding:5px 12px;margin:0;transition:background .15s;
}
[data-testid="stRadio"] div[role="radiogroup"] label:hover{background:rgba(79,140,255,.10);}
[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked){
  background:rgba(79,140,255,.22);
}
[data-testid="stRadio"] div[role="radiogroup"] label p{font-size:12.5px;}
[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child{display:none;}
[data-testid="stRadio"] div[role="radiogroup"] label > :first-child:not(p):not(:has(p)){display:none !important;}
[data-testid="stRadio"] div[role="radiogroup"] label > :first-child:not([data-testid="stMarkdownContainer"]):not(p):not(:has(p)){display:none !important;}

/* 输入框 */
[data-testid="stChatInput"]{
  background:var(--panel);border:1px solid var(--line);border-radius:10px;
}
[data-testid="stChatInput"] textarea{
  background:transparent !important;color:var(--text) !important;font-size:13.5px;
}
[data-testid="stChatInput"] textarea::placeholder{color:#6d80a0;}
[data-testid="stTextArea"] textarea{
  background:var(--sunk) !important;color:var(--text) !important;
  border:1px solid var(--line) !important;border-radius:8px !important;font-size:13px;
}
[data-testid="stBottomBlockContainer"]{background:transparent;}
[data-testid="stBottom"]>div{background:linear-gradient(180deg,rgba(13,23,40,0) 0%,rgba(13,23,40,.94) 38%);}

/* 上传区 */
[data-testid="stFileUploaderDropzone"]{
  background:var(--sunk);border:1px dashed #2c4265;border-radius:8px;
}
[data-testid="stFileUploaderDropzone"] span,
[data-testid="stFileUploaderDropzone"] small{color:var(--muted) !important;font-size:11.5px !important;}

/* 图表面板 */
[data-testid="stVegaLiteChart"],[data-testid="stArrowVegaLiteChart"]{
  background:var(--sunk);border:1px solid var(--line);border-radius:10px;padding:6px;
}
</style>
"""
st.markdown(SKIN, unsafe_allow_html=True)


# ============================================================
# 0. 通用工具
# ============================================================

M32 = 0xFFFFFFFF


class Rng:
    """与前端版本一致的 mulberry32 伪随机数，保证数据可复现。"""

    def __init__(self, seed: int):
        self.s = seed & M32

    def __call__(self) -> float:
        self.s = (self.s + 0x6D2B79F5) & M32
        t = self.s
        t = (t ^ (t >> 15)) * ((1 | t) & M32) & M32
        t = (t + (t ^ (t >> 7)) * ((61 | t) & M32) & M32) & M32 ^ t
        t &= M32
        return ((t ^ (t >> 14)) & M32) / 4294967296.0


def pick(rnd: Rng, arr):
    return arr[int(rnd() * len(arr))]


def rand_int(rnd: Rng, a: int, b: int) -> int:
    return a + int(rnd() * (b - a + 1))


def pad2(n) -> str:
    return str(n).zfill(2)


def fmt(n) -> str:
    """1234 -> 1,234；1234.5 -> 1,234.50"""
    if n is None:
        return "-"
    if isinstance(n, float):
        if math.isnan(n):
            return "-"
        if float(n).is_integer():
            return f"{int(n):,}"
        return f"{n:,.2f}"
    if isinstance(n, int):
        return f"{n:,}"
    return str(n)


def pct(n, d) -> str:
    return f"{n / d * 100:.1f}%" if d else "-"


MISSING_RE = re.compile(r"^(|n/a|na|null|nan|none|nil|无|未知|-|—|--|\?)$", re.I)


def is_missing(v) -> bool:
    return v is None or bool(MISSING_RE.match(str(v).strip()))


def to_num(v):
    """把「￥1,299.00」「12k」这类脏数字转成 float，失败返回 None。"""
    if v is None:
        return None
    s = str(v).strip()
    if not s or MISSING_RE.match(s):
        return None
    s = re.sub(r"[￥¥$,\s]", "", s)
    s = re.sub(r"元|块", "", s)
    try:
        return float(s)
    except ValueError:
        return None


def quantile(sorted_vals, q: float) -> float:
    if not sorted_vals:
        return float("nan")
    pos = (len(sorted_vals) - 1) * q
    base = int(math.floor(pos))
    rest = pos - base
    if base + 1 < len(sorted_vals):
        return sorted_vals[base] + rest * (sorted_vals[base + 1] - sorted_vals[base])
    return sorted_vals[base]


# ============================================================
# 1. 内置数据生成器（12 份，故意埋脏）
# ============================================================


def gen_orders():
    rnd = Rng(20261221)
    columns = ["订单号", "下单日期", "客户ID", "商品", "数量", "单价", "金额", "城市", "备注"]
    goods = [
        ("机械键盘", 399), ("蓝牙耳机", 249), ("显示器支架", 159), ("USB扩展坞", 129),
        ("移动硬盘", 459), ("鼠标垫", 39), ("无线路由器", 199), ("高清摄像头", 229),
        ("笔记本支架", 99), ("键盘腕托", 59),
    ]
    cities = ["武汉", "长沙", "郑州", "南昌", "合肥", "宜昌", "襄阳", "岳阳"]
    keys = ["急件", "需发票", "", "", "", "N/A", "null", "无", "顺丰", "", ""]

    rows = []
    for i in range(300):
        order_no = "SO" + str(20260001 + i)
        y, m, d = 2026, rand_int(rnd, 1, 5), rand_int(rnd, 1, 28)
        style = rand_int(rnd, 0, 2)
        if style == 0:
            date_str = f"{y}-{pad2(m)}-{pad2(d)}"
        elif style == 1:
            date_str = f"{y}/{m}/{d}"
        else:
            date_str = f"{pad2(m)}/{pad2(d)}/{y}"

        g = pick(rnd, goods)
        qty = rand_int(rnd, 1, 4)
        if rnd() < 0.02:
            qty = 0
        elif rnd() < 0.02:
            qty = -1

        price_val = g[1] * (rand_int(rnd, 1, 3) if rnd() < 0.35 else 1)
        if rnd() < 0.35:
            price_cell = "￥" + f"{price_val:,.2f}"
        else:
            price_cell = str(price_val)

        amount = qty * price_val
        if rnd() < 0.017:
            amount = 12800

        cust = "U" + str(rand_int(rnd, 1, 120)).zfill(4)
        rows.append([order_no, date_str, cust, g[0], str(qty), price_cell,
                     str(amount), pick(rnd, cities), pick(rnd, keys)])

    for _ in range(15):  # 完全重复行
        rows.append(list(rows[rand_int(rnd, 0, len(rows) - 1)]))
    for _ in range(8):  # 订单号撞车
        a, b = rand_int(rnd, 0, 60), rand_int(rnd, 200, 290)
        rows[b][0] = rows[a][0]
    return columns, rows


REVIEW_POS = [
    "物流很快，包装完好，东西比我想象的还好，推荐购买",
    "质量真不错，用了一周没出问题，性价比很高，会回购",
    "价格实惠，做工细致，外观也漂亮，满意",
    "客服态度很好，我反馈的问题当天就解决了，点赞",
    "第二次买了，一如既往地好用，值得推荐",
    "收到货很惊喜，比同价位的强太多了，好评",
    "用起来很顺手，说明书清楚，上手简单，喜欢",
    "细节做得很到位，手感舒服，值得这个价",
]
REVIEW_NEU = [
    "东西一般吧，能用，没什么特别的",
    "还没拆封，先给个中评，用了再追评",
    "和图片差不多，不好也不差，就这样",
    "发货有点慢，东西还行，不算惊喜",
    "功能都有，就是感觉做工一般般",
]
REVIEW_NEG = [
    "收到就有划痕，做工粗糙，很失望",
    "用了两天就坏了，联系客服没人理，差评",
    "和描述完全不符，已经退货了，不推荐",
    "价格太贵，质量很一般，后悔买了",
    "包装破损，里面的东西还有异味，不能接受",
    "续航太差，一天要充两次电，非常不满意",
    "按键手感很硬，用久了手指疼，不建议买",
]
REVIEW_TRICKY = [
    "不算贵，但是真的不好用，退货了",
    "不是不好，是真的很差，别买",
    "外观不错，可惜质量不行，用了三天就卡",
    "物流慢得要命，东西倒是没问题，勉强给个中评",
    "没有想象中差，但也谈不上好，一般般",
    "客服说没问题，实际根本用不了，太坑了",
]


def gen_reviews():
    rnd = Rng(88991)
    columns = ["评价ID", "用户", "评分", "评价文本", "日期", "平台"]
    users = ["小明", "阿杰", "Kevin", "橙子", "老张", "Lily", "阿May", "张三", "王五", "小陈"]
    platforms = ["淘宝", "京东", "拼多多", "抖音商城"]
    rows = []
    for i in range(200):
        r = rnd()
        if r < 0.14:
            text, score = pick(rnd, REVIEW_TRICKY), rand_int(rnd, 1, 3)
        elif r < 0.62:
            text, score = pick(rnd, REVIEW_POS), rand_int(rnd, 4, 5)
        elif r < 0.80:
            text, score = pick(rnd, REVIEW_NEU), 3
        else:
            text, score = pick(rnd, REVIEW_NEG), rand_int(rnd, 1, 2)
        m, d = rand_int(rnd, 1, 12), rand_int(rnd, 1, 28)
        rows.append(["R" + str(i + 1).zfill(4), pick(rnd, users), str(score),
                     text, f"2026-{pad2(m)}-{pad2(d)}", pick(rnd, platforms)])
    return columns, rows


def gen_users():
    rnd = Rng(555123)
    columns = ["用户ID", "姓名", "手机号", "年龄", "城市", "注册日期"]
    surnames = ["张", "王", "李", "赵", "陈", "刘", "杨", "黄", "周", "吴"]
    names = ["伟", "芳", "娜", "敏", "静", "磊", "洋", "勇", "艳", "杰", "涛", "明"]
    cities = ["武汉", "长沙", "郑州", "南昌", "合肥"]
    rows = []
    for i in range(120):
        uid = "U" + str(i + 1).zfill(4)
        name = pick(rnd, surnames) + pick(rnd, names)
        core = "138" + str(rand_int(rnd, 10000000, 99999999))
        style = rand_int(rnd, 0, 4)
        if style == 0:
            phone = core
        elif style == 1:
            phone = core[:3] + "-" + core[3:7] + "-" + core[7:]
        elif style == 2:
            phone = "+86" + core
        elif style == 3:
            phone = " " + core + " "
        else:
            phone = pick(rnd, ["", "N/A", "无", "null"])

        age = str(rand_int(rnd, 18, 45))
        ar = rnd()
        if ar < 0.04:
            age = "0"
        elif ar < 0.07:
            age = "200"
        elif ar < 0.12:
            age = pick(rnd, ["", "N/A", "未知"])

        city = pick(rnd, ["", "N/A", "null"]) if rnd() < 0.40 else pick(rnd, cities)
        m, d = rand_int(rnd, 1, 12), rand_int(rnd, 1, 28)
        rows.append([uid, name, phone, age, city, f"2025-{pad2(m)}-{pad2(d)}"])
    return columns, rows


def gen_sales():
    rnd = Rng(31415)
    columns = ["日期", "门店", "品类", "销售额", "客流量", "客单价"]
    stores = ["武昌店", "汉口店", "洪山店", "江夏店", "青山店"]
    cats = ["饮料", "零食", "生鲜", "日化", "烘焙"]
    rows = []
    for _ in range(150):
        m, d = rand_int(rnd, 1, 6), rand_int(rnd, 1, 28)
        amount = rand_int(rnd, 3000, 28000)
        r = rnd()
        if r < 0.06:
            amount = -rand_int(rnd, 500, 3000)
        elif r < 0.10:
            amount = 999999
        traffic = rand_int(rnd, 40, 900)
        if rnd() < 0.05:
            traffic = 0
        avg = round(amount / traffic) if traffic else 0
        rows.append([f"2026-{pad2(m)}-{pad2(d)}", pick(rnd, stores), pick(rnd, cats),
                     str(amount), str(traffic), str(avg)])
    return columns, rows


NEWS_TEXT = "\n\n".join([
    "人工智能正在改变我们的工作方式。过去需要分析师手工打开表格、一行行复制粘贴，现在只要写几行代码就能自动读取、清洗和统计。",
    "Python 的数据分析工具链已经比较成熟，pandas 负责表格处理，matplotlib 负责画图，jieba 负责中文分词，自然语言处理让文本分析进入新的阶段。",
    "大语言模型出现以后，很多原来需要专业团队才能完成的任务，现在一个人也做得动了。不过工具再好，前提还是数据要干净，指标要清楚，不然算出来的结果没法用。",
    "在制造业现场，传感器每天产生大量数据，设备状态、能耗、良品率都需要实时监控。数据分析不再是互联网公司的专属技能，传统行业同样需要。",
])


def gen_news():
    return ["正文"], [[NEWS_TEXT]]


TICKETS = [
    "用户：我买的耳机左耳没声音，怎么回事\n客服：您好，请先确认是否配对成功，长按三秒重置试试。\n用户：试了两次，还是没声音，是不是坏的\n客服：非常抱歉给您带来不便，我这边为您登记换货，48 小时内会有专员联系您。\n用户：行吧，希望快点，我这边比较急\n客服：已为您加急处理，感谢理解。",
    "用户：订单显示已签收，但我没收到货\n客服：麻烦提供一下订单号，我帮您查物流轨迹。\n用户：SO20260088\n客服：查询到包裹在驿站暂存，取件码 8823，麻烦您去取一下。\n用户：哦，好的，谢谢\n客服：不客气，有问题随时联系。",
    "用户：你们这个价格比隔壁贵了不少\n客服：我们的商品包含两年质保和上门服务，价格会略高一些。\n用户：质保是虚的吧，坏了还不是要寄回去\n客服：质保期内我们承担双向运费，不需要您付费。\n用户：那还行，我再考虑下。",
    "用户：发票什么时候能开\n客服：下单时勾选开票，发货后三个工作日内会发到您邮箱。\n用户：我没找到勾选的地方\n客服：可以在订单详情页补开，我现在帮您提交。\n用户：好，麻烦你。",
    "用户：这个颜色和图片差太多了吧，明显偏暗\n客服：屏幕显示会有色差，实物是深灰偏蓝。\n用户：那也差太多了，我要退货\n客服：可以，已为您发起退货，运费我们承担。\n用户：这还差不多。",
    "用户：能不能便宜点，我要买三个\n客服：满三件可以享九折，我给您发个优惠券。\n用户：九折还是有点贵\n客服：已经是目前能给到的最低价了，您可以关注一下活动日。\n用户：那我再等等。",
    "用户：物流三天没更新了，是不是丢件了\n客服：我查一下，包裹目前在分拨中心，预计明天到达。\n用户：每次都说预计明天\n客服：理解您的心情，我这边已经催单，如有异常会第一时间通知您。",
    "用户：说明书是英文的，看不懂\n客服：我们提供中文电子版，稍后发到您下单的手机号。\n用户：能不能直接发微信\n客服：可以的，稍后添加您。\n用户：好，谢谢。",
]

COMMENTS_POOL = [
    "包装很结实，里外两层气泡膜，东西一点没磕到，好评",
    "用了三天，续航确实比之前那款强，一天一充够了",
    "颜色比图片深一点，但质感不错，能接受",
    "按键有点松，按下去回弹慢，做工一般",
    "客服回复很快，我问了七八个问题都耐心答了",
    "价格偏高，同配置的别家便宜一百多，不太值",
    "到手就发现屏幕有一道细划痕，申请换货了",
    "音质超出预期，低音有量感，这个价位很可以",
    "说明书太简单了，装了半天才搞明白怎么连",
    "第二次回购，送朋友的，一如既往稳定",
    "快递慢，下单五天还没到，体验很差",
    "接口有点紧，插拔费劲，怕用久了会松",
    "外观简洁，放桌上不占地方，挺喜欢",
    "收到的时候盒子是瘪的，里面东西没事，就是心里不舒服",
    "功能都能用，但塑料感重，不像这个价格的东西",
    "用了两周没出问题，稳定性还行，继续观察",
    "赠品没了，问客服说送完了，有点失望",
    "尺寸比想象的大，量了一下和详情页写的一致，是我没看清",
    "散热一般，连续用两小时外壳有点烫",
    "性价比很高，该有的功能都有，推荐学生党",
    "开机有异响，联系售后让寄回去检测，麻烦",
    "颜色很正，做工细致，细节处理得不错",
    "充电口有点歪，能充上但是看着别扭",
    "物流很快，隔天就到了，包装也完好",
    "声音有点闷，调了均衡器好一些，凑合能用",
    "收到货当天就试了，做工比预期扎实，满意",
    "手感偏滑，握久了容易出汗，不太舒服",
    "尺寸刚好，放包里不占地方，出门带着方便",
    "连接偶尔断一下，重连就好，不算大毛病",
    "说明书有图，照着装十分钟搞定，省心",
    "用了半年没坏，这次又买了同款送人",
    "收到时包装是二次封的，心里不太舒服",
    "比我旧的那台轻一半，出门轻松多了",
    "卖家发货很快，但快递中途放错站，绕了两天",
    "屏幕边框有点宽，看视频还行，办公略挤",
    "价格合适，功能齐全，学生用足够了",
    "开箱有股塑料味，晾了两天才散",
    "按键声音偏大，晚上用会吵到别人",
    "客服很耐心，帮我远程调好了参数",
    "收到就有电，开机即用，这点好评",
    "线材偏短，桌子大一点就不够长",
    "用了两周出现过一次自动重启，之后没再犯",
    "颜值在线，摆在桌面上很好看",
    "附赠的收纳袋很实用，细节加分",
    "价格比官网贵，事后才发现，有点亏",
    "声音层次清楚，听人声很舒服",
    "外壳一按就有异响，做工不太行",
    "一直在用这个牌子，稳定性没让人失望",
    "拍照偏色明显，实物比图深两个度",
    "售后响应慢，报修三天才有人联系",
]


def gen_tickets():
    return ["对话记录"], [[s] for s in TICKETS]


def gen_comments_txt():
    rnd = Rng(70707)
    pool = COMMENTS_POOL[:]
    for i in range(len(pool) - 1, 0, -1):  # 洗牌，避免同一批顺序太整齐
        j = int(rnd() * (i + 1))
        pool[i], pool[j] = pool[j], pool[i]
    return ["评论"], [[s] for s in pool]


def gen_scores():
    rnd = Rng(20251212)
    columns = ["学号", "姓名", "班级", "高数", "大物", "Python", "总分"]
    surnames = ["张", "王", "李", "赵", "陈", "刘", "杨", "黄", "周", "吴", "徐", "孙"]
    names = ["伟", "芳", "娜", "敏", "静", "磊", "洋", "勇", "艳", "杰", "涛", "明", "婷", "浩"]
    classes = ["电信1班", "电信2班", "通信1班", "自动化1班"]
    rows = []

    def mk():
        r = rnd()
        if r < 0.05:
            return "-"
        if r < 0.12:
            return f"{rand_int(rnd, 30, 50) / 10:.1f}"
        if r < 0.16:
            return "缺考"
        return str(rand_int(rnd, 45, 98))

    for i in range(200):
        sid = "20253" + str(1000 + i)
        name = pick(rnd, surnames) + pick(rnd, names)
        cls = pick(rnd, classes)
        a, b, c = mk(), mk(), mk()
        na, nb, nc = to_num(a), to_num(b), to_num(c)
        if None not in (na, nb, nc) and na > 10 and nb > 10 and nc > 10:
            total = str(int(na + nb + nc))
        elif rnd() < 0.5:
            total = "待定"
        else:
            total = ""
        rows.append([sid, name, cls, a, b, c, total])

    for i in range(6):  # 学号重复
        rows[180 + i][0] = rows[i * 7][0]
    return columns, rows


def gen_logistics():
    rnd = Rng(90210)
    columns = ["运单号", "发货城市", "收货城市", "下单日期", "签收日期", "运输天数", "运费"]
    cities = ["武汉", "长沙", "郑州", "南昌", "合肥", "宜昌", "上海", "广州"]
    rows = []
    for i in range(180):
        m, d = rand_int(rnd, 1, 6), rand_int(rnd, 1, 25)
        send = f"2026-{pad2(m)}-{pad2(d)}"
        days = rand_int(rnd, 1, 7)
        r = rnd()
        if r < 0.06:
            days = -rand_int(rnd, 1, 5)
        elif r < 0.09:
            days = 999
        sd = date(2026, m, 1) + timedelta(days=d - 1 + days)
        sign = f"2026/{sd.month}/{sd.day}"
        fee = str(rand_int(rnd, 8, 35)) + "元" if rnd() < 0.3 else str(rand_int(rnd, 8, 35))
        rows.append(["YD" + str(880000 + i), pick(rnd, cities), pick(rnd, cities),
                     send, sign, str(days), fee])
    return columns, rows


def gen_staff():
    rnd = Rng(20260721)
    columns = ["工号", "姓名", "部门", "入职日期", "月薪", "绩效", "邮箱"]
    depts = ["研发部", "市场部", "销售部", "人事部", "财务部", "客服部"]
    sur = "赵钱孙李周吴郑王冯陈卫蒋沈韩杨朱秦许何吕施张孔曹严华金魏陶姜"
    given = ["伟", "芳", "娜", "秀英", "敏", "静", "丽", "强", "磊", "洋", "艳", "勇",
             "军", "杰", "娟", "涛", "明", "超", "霞", "琳"]
    perf = ["A", "B", "B", "C", "A+", "", "N/A", "优", "良", "3.5", "4.0"]

    rows = []
    for i in range(200):
        eid = "E" + str(1001 + i)
        name = sur[rand_int(rnd, 0, len(sur) - 1)] + pick(rnd, given)
        dept = pick(rnd, ["", "N/A", "待定"]) if rnd() < 0.06 else pick(rnd, depts)
        y, m, d = rand_int(rnd, 2015, 2026), rand_int(rnd, 1, 12), rand_int(rnd, 1, 28)
        style = rand_int(rnd, 0, 2)
        if style == 0:
            dt = f"{y}-{pad2(m)}-{pad2(d)}"
        elif style == 1:
            dt = f"{y}/{m}/{d}"
        else:
            dt = f"{y}年{m}月{d}日"

        base = rand_int(rnd, 6000, 28000)
        s = rnd()
        if s < 0.22:
            salary = f"{base / 10000:.1f}万"
        elif s < 0.4:
            salary = f"{round(base / 1000)}k"
        elif s < 0.5:
            salary = "￥" + f"{base:,}"
        else:
            salary = str(base)

        mail = pick(rnd, ["", "N/A", "无"]) if rnd() < 0.12 else "user" + eid[1:] + "@corp.com"
        rows.append([eid, name, dept, dt, salary, pick(rnd, perf), mail])

    for _ in range(5):  # 一人两条记录
        src = list(rows[rand_int(rnd, 0, len(rows) - 1)])
        src[4] = str(rand_int(rnd, 7000, 20000))
        rows.append(src)
    return columns, rows


def gen_stock():
    rnd = Rng(20260805)
    columns = ["SKU", "品名", "类别", "库存", "单价", "上架日期", "状态"]
    cats = ["数码", "数码产品", "配件", "外设", "办公", "办公用品"]
    names = ["机械键盘", "蓝牙耳机", "显示器支架", "USB扩展坞", "移动硬盘", "鼠标垫",
             "无线路由器", "高清摄像头", "笔记本支架", "键盘腕托", "显示器", "HDMI线"]
    rows = []
    for i in range(160):
        sku = "SKU" + str(30001 + i)
        t = rnd()
        if t < 0.09:
            stock = str(-rand_int(rnd, 1, 30))
        elif t < 0.16:
            stock = "99999"
        elif t < 0.22:
            stock = pick(rnd, ["", "N/A", "待盘"])
        else:
            stock = str(rand_int(rnd, 5, 480))

        price = rand_int(rnd, 19, 1299)
        ps = rnd()
        price_cell = f"{price}元" if ps < 0.2 else (f"￥{price}" if ps < 0.35 else str(price))
        y = 2025 + (0 if rnd() < 0.5 else 1)
        dt = f"{y}-{pad2(rand_int(rnd, 1, 12))}-{pad2(rand_int(rnd, 1, 28))}"
        rows.append([sku, pick(rnd, names), pick(rnd, cats), stock, price_cell, dt,
                     pick(rnd, ["在售", "在售", "在售", "下架", "售罄", "", "N/A"])])

    for _ in range(10):
        src = list(rows[rand_int(rnd, 0, len(rows) - 1)])
        src[3] = str(rand_int(rnd, 0, 200))
        rows.append(src)
    return columns, rows


def gen_weather():
    rnd = Rng(20260913)
    columns = ["观测日期", "城市", "最高温", "最低温", "降水量", "湿度", "风向"]
    cities = ["武汉", "咸宁", "宜昌", "襄阳", "长沙", "南昌", "合肥", "郑州"]
    winds = ["北风", "南风", "东风", "西风", "东南风", "静风", "", "N/A"]
    rows = []
    for day in range(1, 31):
        for city in cities:
            low = rand_int(rnd, 18, 27)
            high = low + rand_int(rnd, 3, 11)
            high_cell = f"{high}℃" if rnd() < 0.22 else str(high)
            low_cell = f"{low}℃" if rnd() < 0.22 else str(low)
            if rnd() < 0.03:
                high_cell, low_cell = low_cell, high_cell
            rain = "微量" if rnd() < 0.2 else ("–" if rnd() < 0.22 else str(rand_int(rnd, 0, 90)))
            hum = rand_int(rnd, 48, 96)
            hum_cell = f"{hum}%" if rnd() < 0.3 else str(hum)
            rows.append([f"2026-07-{pad2(day)}", city, high_cell, low_cell,
                         rain, hum_cell, pick(rnd, winds)])

    for _ in range(8):
        rows.append(list(rows[rand_int(rnd, 0, len(rows) - 1)]))
    return columns, rows


def gen_weblog():
    rnd = Rng(20261017)
    columns = ["访问时间", "用户ID", "页面", "停留秒数", "设备", "来源", "是否转化"]
    pages = ["/首页", "/商品详情", "/购物车", "/结算", "/个人中心", "/搜索"]
    devices = ["iOS", "ios", "Android", "android", "PC", "苹果", "安卓", ""]
    sources = ["直接访问", "搜索", "朋友圈", "广告", "", "N/A"]
    rows = []
    for _ in range(300):
        day = rand_int(rnd, 1, 7)
        ts = f"2026-10-{pad2(day)} {pad2(rand_int(rnd, 0, 23))}:{pad2(rand_int(rnd, 0, 59))}:{pad2(rand_int(rnd, 0, 59))}"
        uid = "U" + str(rand_int(rnd, 1, 800)).zfill(4)
        t = rnd()
        if t < 0.06:
            stay = "99999"
        elif t < 0.16:
            stay = str(rand_int(rnd, 5, 600)) + "s"
        elif t < 0.2:
            stay = "0"
        else:
            stay = str(rand_int(rnd, 8, 620))
        rows.append([ts, uid, pick(rnd, pages), stay, pick(rnd, devices), pick(rnd, sources),
                     pick(rnd, ["1", "0", "Y", "N", "是", "否", "TRUE", "false"])])
    return columns, rows


def gen_orders_jun():
    rnd = Rng(20261111)
    columns = ["订单号", "下单日期", "客户ID", "商品", "数量", "单价", "金额", "城市", "备注"]
    goods = [
        ("机械键盘", 399), ("蓝牙耳机", 249), ("显示器支架", 159), ("USB扩展坞", 129),
        ("移动硬盘", 459), ("鼠标垫", 39), ("无线路由器", 199), ("高清摄像头", 229),
        ("笔记本支架", 99), ("键盘腕托", 59),
    ]
    cities = ["武汉", "长沙", "郑州", "南昌", "合肥", "宜昌", "襄阳", "岳阳"]
    notes = ["", "", "", "需发票", "急件", "顺丰"]
    rows = []
    for i in range(120):
        g = pick(rnd, goods)
        qty = rand_int(rnd, 1, 4)
        price = g[1]
        price_cell = ("￥" + f"{price:,.2f}") if rnd() < 0.3 else str(price)
        rows.append(["SO" + str(20260601 + i), f"2026-06-{pad2(rand_int(rnd, 1, 30))}",
                     "U" + str(rand_int(rnd, 1, 120)).zfill(4), g[0], str(qty), price_cell,
                     str(qty * price), pick(rnd, cities), pick(rnd, notes)])
    for _ in range(2):
        rows.append(list(rows[rand_int(rnd, 0, len(rows) - 1)]))
    return columns, rows


DATASETS = {
    "orders": {
        "name": "订单明细_脏.csv", "icon": "🧾", "kind": "table", "textCol": "备注",
        "desc": "300 条电商订单，一张典型的「拿到手不能直接用」的表。埋了 6 类常见脏点，正好用来演示清洗流程。",
        "dirty": ["重复行 15 条", "订单号重复 8 个", "金额带￥和逗号", "N/A 缺失",
                  "三种日期格式", "12800 离群值"],
        "build": gen_orders,
    },
    "reviews": {
        "name": "产品评价_200条.csv", "icon": "💬", "kind": "table", "textCol": "评价文本",
        "desc": "200 条中文产品评价，评分 1~5 与文本情感基本对齐，另外掺了 6 条带否定和转折的难例。",
        "dirty": ["否定句", "转折句", "评分与文本不完全一致"],
        "build": gen_reviews,
    },
    "users": {
        "name": "用户表_缺失.csv", "icon": "👤", "kind": "table", "textCol": "姓名",
        "desc": "120 个用户，专治各种不规整：手机号四种写法、年龄出现 0 和 200、城市缺失率 40%。",
        "dirty": ["手机号格式混乱", "年龄异常 0/200", "城市缺失 40%"],
        "build": gen_users,
    },
    "sales": {
        "name": "销售流水_异常.csv", "icon": "📈", "kind": "table", "textCol": "门店",
        "desc": "150 条门店日流水，混入了退货产生的负数、录入错误造成的 999999，以及客流为 0 的记录。",
        "dirty": ["负销售额", "999999 极端值", "客流为 0"],
        "build": gen_sales,
    },
    "news": {
        "name": "新闻稿_纯文本.txt", "icon": "📄", "kind": "text", "textCol": "正文",
        "desc": "四段中文新闻稿，没有表格结构，专门用来演示「帮我统计这篇文章的字数 / 词频 / 情感」。",
        "dirty": ["无表头", "长文本"],
        "build": gen_news,
    },
    "scores": {
        "name": "学生成绩_混制.csv", "icon": "🎓", "kind": "table", "textCol": "姓名",
        "desc": "200 条学生成绩，最麻烦的是百分制和五分制混在同一列，还有「-」「缺考」这类非数字。",
        "dirty": ["百分制/五分制混用", "缺考记-", "总分含「待定」", "学号重复 6 个"],
        "build": gen_scores,
    },
    "logistics": {
        "name": "物流时效_异常.csv", "icon": "🚚", "kind": "table", "textCol": "运单号",
        "desc": "180 条运单，运输天数出现负数和 999，运费有的带「元」字，日期两种写法混用。",
        "dirty": ["负运输天数", "999 异常", "运费带单位", "日期格式不一"],
        "build": gen_logistics,
    },
    "staff": {
        "name": "员工花名册_脏.csv", "icon": "🧑‍💼", "kind": "table", "textCol": "姓名",
        "desc": "205 名员工的人事档案。月薪同一个意思四种写法（1.2万 / 12k / ￥12000 / 12000），入职日期三套格式，邮箱和部门有缺。",
        "dirty": ["工号重复 5 个", "月薪四种写法", "入职日期三格式", "邮箱缺失 12%"],
        "build": gen_staff,
    },
    "stock": {
        "name": "商品库存_异常.csv", "icon": "📦", "kind": "table", "textCol": "品名",
        "desc": "170 条库存记录。负数代表超卖、99999 是系统占位、单价有时带「元」，还有 10 个 SKU 录了两遍且库存对不上。",
        "dirty": ["负库存 9%", "99999 占位", "SKU 重复 10 个", "类别别名混用"],
        "build": gen_stock,
    },
    "weather": {
        "name": "气象观测_缺测.csv", "icon": "🌡️", "kind": "table", "textCol": "城市",
        "desc": "8 座城市 30 天的观测记录。温度有的带「℃」，缺测写成「–」，降水量里的「微量」不是数字，还混进了最高温低于最低温的错行。",
        "dirty": ["最高温<最低温", "缺测记–", "降水写「微量」", "同城同日重复"],
        "build": gen_weather,
    },
    "weblog": {
        "name": "网站访问日志_脏.csv", "icon": "🌐", "kind": "table", "textCol": "页面",
        "desc": "300 条站点访问日志。停留时长有的带 s，还混了 99999；设备 iOS/ios/苹果 三种写法；「是否转化」列有 1/0/Y/N/是/否 五种编码。",
        "dirty": ["设备别名不统一", "转化五种编码", "99999 异常", "停留带单位"],
        "build": gen_weblog,
    },
    "ordersJun": {
        "name": "订单明细_6月.csv", "icon": "🗓️", "kind": "table", "textCol": "备注",
        "desc": "122 条六月订单，列名和「订单明细_脏」一模一样，但干净得多。拿它和上面那份一起勾选，就能演示按行合并。",
        "dirty": ["仅 2 条重复", "金额仍带￥"],
        "build": gen_orders_jun,
    },
}

SENTI_CORPUS = {
    "comments": {"name": "商品短评_50条.txt", "icon": "⭐",
                 "desc": "50 条商品短评，每条一两句，正负混在一起，还掺了反讽。", "build": gen_comments_txt},
    "tickets": {"name": "客服对话_8段.txt", "icon": "🎧",
                "desc": "8 段完整客服会话，有抱怨、有妥协、有满意，情绪起伏明显。", "build": gen_tickets},
}


class Dataset:
    """表格数据：列名 + 行（全部保留原始字符串形态，方便展示脏样子）。"""

    __slots__ = ("key", "name", "icon", "kind", "textCol", "columns", "rows", "desc", "dirty")

    def __init__(self, key, columns, rows, name="", icon="", kind="table",
                 text_col=None, desc="", dirty=None):
        self.key = key
        self.name = name
        self.icon = icon
        self.kind = kind
        self.textCol = text_col
        self.columns = list(columns)
        self.rows = rows
        self.desc = desc
        self.dirty = dirty or []


@st.cache_resource(show_spinner=False)
def build_dataset(key: str):
    meta = DATASETS[key]
    cols, rows = meta["build"]()
    return Dataset(key, cols, rows, meta["name"], meta["icon"], meta["kind"],
                   meta["textCol"], meta["desc"], meta["dirty"])


def get_dataset(key: str) -> Dataset:
    return build_dataset(key)


# ============================================================
# 2. 表格画像 / 健康分
# ============================================================

DATE_STR_RE = re.compile(r"^\d{4}[-/.年]\d{1,2}[-/.月]\d{1,2}")
DATE_MD_RE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")


def infer_type(ds: Dataset, col_idx: int) -> str:
    num = dts = total = 0
    for r in ds.rows:
        v = r[col_idx]
        if is_missing(v):
            continue
        total += 1
        if to_num(v) is not None:
            num += 1
        elif DATE_STR_RE.match(str(v).strip()) or DATE_MD_RE.match(str(v).strip()):
            dts += 1
    if not total:
        return "空列"
    if num / total > 0.9:
        return "数值"
    if dts / total > 0.9:
        return "日期"
    return "文本"


def profile(ds: Dataset):
    out = []
    for i, name in enumerate(ds.columns):
        miss = 0
        uniq = set()
        nums = []
        for r in ds.rows:
            v = r[i]
            if is_missing(v):
                miss += 1
                continue
            uniq.add(str(v))
            n = to_num(v)
            if n is not None:
                nums.append(n)
        out.append({
            "name": name, "index": i, "type": infer_type(ds, i),
            "miss": miss,
            "missRate": miss / len(ds.rows) if ds.rows else 0,
            "uniq": len(uniq), "nums": nums,
        })
    return out


def health(ds: Dataset) -> dict:
    cached = getattr(ds, "_health", None)
    if cached:
        return cached

    p = profile(ds)
    rows = len(ds.rows)
    cols = len(ds.columns) or 1
    cells = max(1, rows * cols)

    miss = sum(c["miss"] for c in p)

    seen = set()
    dup = 0
    for r in ds.rows:
        k = "\x01".join(str(x) for x in r)
        if k in seen:
            dup += 1
        else:
            seen.add(k)

    bounds = []
    for c in p:
        if c["type"] != "数值" or len(c["nums"]) < 5:
            continue
        s = sorted(c["nums"])
        q1, q3 = quantile(s, 0.25), quantile(s, 0.75)
        iqr = q3 - q1
        if iqr > 0:
            bounds.append((c["index"], q1 - 3 * iqr, q3 + 3 * iqr))

    bad = 0
    if bounds:
        for r in ds.rows:
            for idx, low, high in bounds:
                v = to_num(r[idx])
                if v is not None and (v < low or v > high):
                    bad += 1
                    break

    messy = 0
    mixed_cols = []
    for c in p:
        with_unit = numericish = 0
        for r in ds.rows:
            v = r[c["index"]]
            if is_missing(v):
                continue
            s = str(v).strip()
            if re.search(r"[0-9]", s):
                numericish += 1
            if re.search(r"[￥¥$]|元|万|k$|%|℃", s):
                with_unit += 1
        if numericish >= rows * 0.3 and with_unit >= 3:
            mixed_cols.append(c["name"])
            messy += with_unit

    miss_rate = miss / cells
    dup_rate = dup / rows if rows else 0
    bad_rate = bad / rows if rows else 0

    score = max(0, min(100, round(
        100 - miss_rate * 160 - dup_rate * 300 - bad_rate * 200 - len(mixed_cols) * 8)))

    result = {
        "score": score, "missRate": miss_rate, "dupRate": dup_rate, "badRate": bad_rate,
        "miss": miss, "dup": dup, "bad": bad, "messy": messy, "mixedCols": mixed_cols,
        "cells": cells, "rows": rows, "cols": cols,
    }
    return result


@st.cache_data(show_spinner=False)
def health_of(key: str) -> dict:
    """侧栏每张卡片都要健康分，缓存一下，避免每次交互重算 12 遍。"""
    return health(get_dataset(key))


def avg_text_len(ds: Dataset, tc: dict) -> float:
    length = cnt = 0
    for r in ds.rows:
        v = r[tc["index"]]
        if not is_missing(v):
            length += len(str(v))
            cnt += 1
    return length / cnt if cnt else 0.0


def text_column(ds: Dataset):
    if ds.textCol and ds.textCol in ds.columns:
        return {"index": ds.columns.index(ds.textCol), "name": ds.textCol}
    text_cols = [c for c in profile(ds) if c["type"] == "文本"]
    if not text_cols:
        return None
    best, best_len = None, -1.0
    for c in text_cols:
        length = cnt = 0
        for r in ds.rows:
            v = r[c["index"]]
            if not is_missing(v):
                length += len(str(v))
                cnt += 1
        avg = length / cnt if cnt else 0
        if avg > best_len:
            best_len, best = avg, c
    return {"index": best["index"], "name": best["name"]}


# ============================================================
# 3. 中文分词
# ============================================================

STOPWORDS = set((
    "的 了 是 在 我 有 和 就 不 人 都 一 一个 上 也 很 到 说 要 去 你 会 着 没有 看 好 自己 这 "
    "那 他 她 它 们 与 及 或 而 但 但是 如果 因为 所以 可以 这个 那个 什么 怎么 还 被 把 给 让 对 中 里 从 "
    "为 以 之 其 于 并 则 就 又 再 更 最 一直 已经 现在 过去 需要 只要 就能 不是 就是 还是 一样 这样 那样 一些 "
    "我们 你们 他们 以及 不过 而且 然后 因此 只是 比较 非常 特别 一个 一些 这种 那次 之后 之前 时候"
).split())

FALLBACK_DICT = set((
    "数据 分析 人工 智能 大语言 模型 工作 方式 过去 分析师 手工 打开 表格 复制 粘贴 现在 代码 自动 读取 "
    "清洗 统计 Python 工具 成熟 处理 负责 画图 中文 分词 自然 语言 文本 阶段 出现 以后 很多 原来 专业 团队 "
    "完成 任务 一个人 前提 还是 干净 指标 清楚 不然 算 结果 没法 使用 制造 现场 传感器 每天 产生 大量 设备 "
    "状态 能耗 良品率 实时 监控 互联网 公司 专属 技能 传统 行业 同样 质量 不错 物流 很快 包装 完好 东西 "
    "想象 推荐 购买 性价比 很高 回购 价格 实惠 做工 细致 外观 漂亮 满意 客服 态度 很好 反馈 问题 当天 解决 "
    "点赞 第二次 一如既往 好用 收到 惊喜 同价位 好评 顺手 说明书 上手 简单 喜欢 细节 到位 手感 舒服 值得 "
    "一般 能用 拆封 中评 追评 图片 差不多 发货 有点 慢 还行 不算 功能 都有 感觉 一般般 划痕 粗糙 失望 两天 "
    "坏了 联系 没人 差评 描述 完全 不符 退货 不推荐 太贵 后悔 破损 异味 接受 续航 太差 一天 两次 不满意 "
    "按键 很硬 手指 建议 涨价"
).split())


def tokenize(text: str):
    clean = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9]+", " ", str(text)).strip()
    if not clean:
        return []
    if HAS_JIEBA:
        words = [w for w in jieba.lcut(clean) if w.strip()]
        if words:
            return words

    out = []
    i = 0
    while i < len(clean):
        matched = ""
        for ln in (4, 3, 2, 1):
            cand = clean[i:i + ln]
            if len(cand) < ln:
                continue
            if ln == 1 or cand in FALLBACK_DICT:
                matched = cand
                break
        if not matched:
            matched = clean[i]
        if matched.strip():
            out.append(matched)
        i += len(matched) or 1
    return out


def word_freq(text: str, top_n: int = 15) -> dict:
    words = tokenize(text)
    kept = [w for w in words if w not in STOPWORDS and len(w) > 1]
    counter = {}
    for w in kept:
        counter[w] = counter.get(w, 0) + 1
    items = sorted(counter.items(), key=lambda kv: -kv[1])
    return {
        "totalTokens": len(words),
        "validTokens": len(kept),
        "unique": len(counter),
        "list": [{"label": k, "value": v} for k, v in items[:top_n]],
        "all": [{"label": k, "value": v} for k, v in items],
    }


# ============================================================
# 4. 情感分析（词典 + 否定 + 程度副词）
# ============================================================

POS_WORDS = set((
    "好 很好 不错 棒 满意 喜欢 推荐 划算 快 清晰 耐用 惊喜 值 赞 优秀 舒服 方便 实惠 "
    "漂亮 精致 细致 到位 顺手 简单 清楚 好用 给力 完美 靠谱 良心 超值 痛快 省心 正品 一致 准时 "
    "热情 耐心 专业 及时 没问题 可以 还行 中意 认可"
).split())

NEG_WORDS = set((
    "差 很差 烂 失望 退货 慢 贵 垃圾 卡 坏 坑 难用 差评 后悔 粗糙 划痕 异味 破损 不符 "
    "太差 不行 不满意 不能接受 没人理 没人 硬 疼 麻烦 吵 重 假 次 亏 郁闷 生气 无语 敷衍 拖延 "
    "错了 少了 漏了 脏 旧 劣质 隐患 报警 死机 闪退 掉线 漏水 断了"
).split())

NEGATORS = ["不", "没", "没有", "无", "非", "别", "未", "不算", "不太", "不够", "不是", "谈不上", "并没有"]
INTENSIFIERS = {
    "非常": 1.7, "特别": 1.6, "太": 1.6, "超": 1.5, "极": 1.8, "十分": 1.6, "很": 1.4,
    "真": 1.4, "最": 1.6, "相当": 1.5, "有点": 0.6, "稍微": 0.5, "比较": 0.8, "还算": 0.7,
}


def sentiment_label(v: float) -> str:
    if v >= 0.6:
        return "正面"
    if v <= 0.4:
        return "负面"
    return "中性"


def sentiment_detail(text: str) -> dict:
    s = str(text)
    score = 0.0
    hits = []
    i = 0
    while i < len(s):
        word, polarity, ln = None, 0, 1
        for L in (3, 2, 1):
            cand = s[i:i + L]
            if len(cand) < L:
                continue
            if cand in POS_WORDS:
                word, polarity, ln = cand, 1, L
                break
            if cand in NEG_WORDS:
                word, polarity, ln = cand, -1, L
                break
        if not word:
            i += 1
            continue

        weight, negated, intensify = 1.0, False, ""
        before = s[max(0, i - 3):i]
        for ng in NEGATORS:
            if ng in before:
                polarity *= -0.85
                weight *= 0.9
                negated = True
                break
        for k, mult in INTENSIFIERS.items():
            if k in before:
                weight *= mult
                intensify = k
                break
        score += polarity * weight
        hits.append({"word": word, "polarity": polarity, "weight": weight,
                     "negated": negated, "intensify": intensify})
        i += ln

    val = max(0.0, min(1.0, 0.5 + math.tanh(score / 2.2) * 0.5))
    return {"score": val, "label": sentiment_label(val), "hits": hits, "raw": score}


def sentiment_score(text: str) -> float:
    return sentiment_detail(text)["score"]


# ============================================================
# 5. 意图识别：同义词组打分
# ============================================================

INTENTS = [
    {"id": "who", "name": "自我介绍",
     "groups": [(9, ["你是谁", "你叫什么", "你的名字", "你是什么", "介绍一下你", "你谁", "你是什么模型", "你哪来的"])]},
    {"id": "help", "name": "能力介绍",
     "groups": [(9, ["你能干什么", "你能做什么", "你会什么", "你会做什么", "能帮我做什么", "有什么功能",
                    "有哪些功能", "功能介绍", "支持什么", "能干吗", "可以做什么", "都能干啥", "你都会啥"]),
                (4, ["帮助", "怎么用", "使用方法", "说明书", "help", "指令"])]},
    {"id": "greet", "name": "打招呼",
     "groups": [(6, ["你好", "您好", "哈喽", "hello", "hi", "在吗", "早上好", "下午好", "晚上好", "嗨"])]},
    {"id": "thanks", "name": "道谢",
     "groups": [(6, ["谢谢", "感谢", "多谢", "辛苦了", "谢了", "thanks", "thx"])]},
    {"id": "overview", "name": "数据概览",
     "groups": [(6, ["概览", "数据概况", "整体情况", "总体情况", "基本情况", "数据全貌", "全貌", "描述性统计"]),
                (4, ["多少行", "几行", "多少列", "几列", "多少条", "几条记录", "多大", "长什么样", "长啥样",
                     "结构", "字段", "列名", "数据量", "多少数据"]),
                (2, ["统计", "查看", "信息", "shape", "describe", "看一下"])]},
    {"id": "textstat", "name": "文本统计",
     "groups": [(9, ["字数", "多少字", "字数统计", "文章长度", "文本长度", "多少句", "句子数", "段落数", "多少个字"]),
                (4, ["文章", "这篇", "文本统计", "篇幅"])]},
    {"id": "dedup", "name": "去重",
     "groups": [(9, ["去重", "删除重复", "删掉重复", "去掉重复", "重复行", "重复数据", "重复项",
                    "duplicated", "drop_duplicates", "一模一样的"]),
                (4, ["重复", "冗余", "相同的行"])]},
    {"id": "missing", "name": "缺失值分析",
     "groups": [(9, ["缺失值", "空值", "缺值", "缺失情况", "补全", "填补", "哪里有缺", "没有值的", "nan"]),
                (4, ["缺失", "空的", "没填", "空着", "null", "n/a", "缺数据", "漏了", "空白"])]},
    {"id": "outlier", "name": "异常值检测",
     "groups": [(9, ["异常值", "离群值", "找异常", "检测异常", "异常数据", "极端值", "outlier", "不正常的值"]),
                (4, ["异常", "离群", "离谱", "不合理", "脏数据", "怪怪的"])]},
    {"id": "wordfreq", "name": "词频统计",
     "groups": [(9, ["词频", "高频词", "词云", "分词统计", "关键词统计", "热词", "出现最多的词",
                    "最常出现的词", "哪些词", "wordfreq"]),
                (4, ["分词", "关键词", "词语", "统计词", "tfidf", "tf-idf"])]},
    {"id": "sentiment", "name": "情感分析",
     "groups": [(9, ["情感分析", "情感倾向", "情绪分析", "正负面", "情感分", "sentiment", "满意度", "好评率", "情绪走向"]),
                (4, ["情感", "情绪", "倾向", "正面", "负面", "好评", "差评", "态度", "心情"])]},
    {"id": "chart", "name": "画图",
     "groups": [(9, ["画个图", "画一张图", "画图", "可视化", "图表", "饼图", "折线图", "散点图",
                    "柱状图", "直方图", "环形图", "出图", "画出来", "画一下"]),
                (4, ["趋势", "占比", "比例", "构成", "走势", "分布", "画个", "看图"])]},
    {"id": "corr", "name": "相关性分析",
     "groups": [(9, ["相关性", "相关系数", "相关性分析", "关联分析", "corr"]),
                (4, ["相关", "关联", "互相影响", "之间有关系"])]},
    {"id": "preview", "name": "看看数据",
     "groups": [(8, ["预览", "前几行", "前10行", "看看数据", "抽样", "抽几条", "数据长什么样", "head"]),
                (3, ["显示", "演示一下", "看一下数据"])]},
    {"id": "clean", "name": "一键清洗",
     "groups": [(9, ["一键清洗", "数据清洗", "清洗数据", "清理数据", "整理数据", "全流程处理", "自动清洗", "洗干净"]),
                (6, ["清洗", "清理", "整理", "处理一下", "修一下"])]},
    {"id": "compare", "name": "多表对比",
     "groups": [(9, ["对比", "比较", "比一比", "哪份", "哪个更", "差异", "差别", "对照", "pk", "横向比"]),
                (4, ["健康分", "体检报告", "质量怎么样"])]},
    {"id": "merge", "name": "合并数据",
     "groups": [(9, ["合并", "拼起来", "拼成一份", "合在一起", "纵向拼接", "拼到一块", "union", "concat", "append"]),
                (4, ["拼接", "接起来", "合起来"])]},
    {"id": "export", "name": "导出数据",
     "groups": [(9, ["导出", "导出数据", "下载", "保存成", "存成", "导出csv", "export", "另存为"]),
                (3, ["保存"])]},
]

FILLERS = ["帮我", "帮忙", "请你", "请帮", "麻烦你", "麻烦", "能不能", "可不可以", "我想", "我要",
           "给我", "帮忙看", "一下", "请问", "可以帮我", "帮我看看"]


def normalize_query(s: str) -> str:
    t = str(s).lower()
    t = re.sub(r"[\s，。、！？；：“”\"'‘’（）()【】\[\]<>《》,.!?;:~—…·\-_/\\]", "", t)
    for w in FILLERS:
        t = t.replace(w, "")
    return t


def recognize(text: str):
    t = normalize_query(text)
    scored = []
    for it in INTENTS:
        score = 0
        pos = 10 ** 9
        hits = []
        for weight, words in it["groups"]:
            for w in words:
                k = normalize_query(w)
                if not k:
                    continue
                at = t.find(k)
                if at >= 0:
                    score += weight
                    hits.append(w)
                    pos = min(pos, at)
        if score > 0:
            scored.append({"intent": it, "score": score, "hits": list(dict.fromkeys(hits)), "pos": pos})

    if not scored:
        return None
    scored.sort(key=lambda x: -x["score"])
    primary = scored[0]
    cand = scored[1] if len(scored) > 1 else None
    second = cand if cand and cand["score"] >= max(4, primary["score"] * 0.55) else None

    first, nxt = primary, None
    if second:
        if second["pos"] < primary["pos"]:
            first, nxt = second, primary
        else:
            nxt = second
    return {
        "intent": first["intent"], "score": first["score"], "hits": first["hits"],
        "second": nxt, "all": scored,
    }


# ============================================================
# 6. 各意图的处理函数（返回可渲染的 payload）
# ============================================================


def payload(title, md="", kpis=None, table=None, charts=None, note="", code="", sub=""):
    return {"title": title, "md": md, "kpis": kpis or [], "table": table,
            "charts": charts or [], "note": note, "code": code, "sub": sub}


def df_from(columns, rows, limit=None):
    data = rows[:limit] if limit else rows
    return pd.DataFrame(data, columns=columns)


def h_overview(ds: Dataset):
    p = profile(ds)
    total_miss = sum(c["miss"] for c in p)
    n_num = sum(1 for c in p if c["type"] == "数值")
    n_txt = sum(1 for c in p if c["type"] == "文本")
    n_date = sum(1 for c in p if c["type"] == "日期")
    table = df_from(
        ["字段", "推断类型", "非空条数", "缺失率", "唯一值"],
        [[c["name"], c["type"], str(len(ds.rows) - c["miss"]),
          pct(c["miss"], len(ds.rows)), str(c["uniq"])] for c in p],
        limit=12,
    )
    md = (f"这张表 **{len(ds.rows)} 行 × {len(ds.columns)} 列**，其中 **{total_miss}** 个单元格是缺失的，"
          f"数值列 {n_num} 个、文本列 {n_txt} 个、日期列 {n_date} 个。\n\n"
          "类型是按「列里 90% 以上的值能不能转成数字 / 日期」推断出来的，不是读文件时自带的——"
          "CSV 没有类型，这一步必须自己判。")
    return payload(
        "数据概览", md,
        kpis=[("行数", fmt(len(ds.rows))), ("列数", fmt(len(ds.columns))),
              ("数值列", str(n_num)), ("缺失单元格", fmt(total_miss))],
        table=table,
        note="下一步通常看缺失值分布（「缺失值」）或直接找异常（「异常值」）。",
        code=(f"df = pd.read_csv('{ds.name}')\n"
              "print(df.shape)          # 行列数\n"
              "print(df.dtypes)         # 每列类型\n"
              "print(df.isna().sum())   # 每列缺失条数\n"
              "print(df.nunique())      # 每列唯一值个数"),
    )


def h_textstat(ds: Dataset):
    tc = text_column(ds)
    if not tc:
        return no_text_column(ds)
    text = "\n".join(str(r[tc["index"]] or "") for r in ds.rows)
    chars = len(re.sub(r"\s", "", text))
    sentences = [s for s in re.split(r"[。！？!?\n]+", text) if s.strip()]
    paragraphs = [s for s in re.split(r"\n+", text) if s.strip()]
    tokens = tokenize(text)
    md = (f"文本取的是 **{tc['name']}** 这一列。字数统计去掉了空格和换行，按中文标点和换行切句。\n\n"
          f"另外分出了 {fmt(len(tokens))} 个词（原始切分，未去停用词）。想看哪些词出现最多，问「词频统计」。")
    return payload(
        "文本统计", md,
        kpis=[("字符数", fmt(chars)), ("句子数", fmt(len(sentences))),
              ("段落数", fmt(len(paragraphs))),
              ("平均句长", f"{chars / max(1, len(sentences)):.1f} 字")],
        code=("text = df['" + tc['name'] + "'].astype(str).str.cat(sep='\\n')\n"
              "chars = len(text.replace(' ', '').replace('\\n', ''))\n"
              "sentences = [s for s in re.split(r'[。！？!?\\n]+', text) if s.strip()]\n"
              "print('字数', chars, '句数', len(sentences))"),
    )


def h_dedup(ds: Dataset):
    seen = {}
    dup = 0
    dup_rows = []
    for i, r in enumerate(ds.rows):
        key = "\x01".join(str(v).strip() for v in r)
        if key in seen:
            dup += 1
            if len(dup_rows) < 6:
                dup_rows.append(list(r) + [str(seen[key] + 1)])
        else:
            seen[key] = i

    pk_name, pk_dup = None, 0
    pk_idx = next((i for i, c in enumerate(ds.columns) if re.search(r"id|号|编号", c, re.I)), -1)
    if pk_idx >= 0:
        pk_name = ds.columns[pk_idx]
        counter = {}
        for r in ds.rows:
            v = str(r[pk_idx]).strip()
            counter[v] = counter.get(v, 0) + 1
        pk_dup = sum(v - 1 for v in counter.values() if v > 1)

    after = len(ds.rows) - dup
    md = f"逐行比对全部字段，找到 **{dup} 条完全重复的行**。"
    if pk_name:
        md += (f"另外，作为主键的 **{pk_name}** 列有 **{pk_dup} 个重复值**——"
               "这类重复更危险，因为两行的其他字段不一样，按整行去重删不掉。")
    md += (f"\n\n去重后剩 **{after} 行**，删掉了 {pct(dup, len(ds.rows))}。"
           "注意 `drop_duplicates` 默认保留第一次出现的那条，如果按时间排序后去重，保留的就是最新记录。")
    table = df_from(ds.columns + ["首次出现在第"], dup_rows, limit=6) if dup else None
    return payload(
        "去重", md,
        kpis=[("原始行数", fmt(len(ds.rows))), ("完全重复", fmt(dup)),
              ("去重后", fmt(after)), ("主键重复", fmt(pk_dup) if pk_name else "无主键")],
        table=table,
        note="去重只能删掉「整行一模一样」的记录。主键冲突要靠业务规则处理，比如按时间取最新一条。",
        code=("# 完全重复的行\ndup = df.duplicated().sum()\n"
              "print('重复行', dup, '占比', round(dup / len(df) * 100, 2), '%')\n\n"
              "df_clean = df.drop_duplicates()\n\n"
              "# 主键重复：按时间排序后保留最新\n"
              "df_clean = df.drop_duplicates(subset='" + (pk_name or "订单号") + "', keep='last')"),
    )


def h_missing(ds: Dataset):
    p = profile(ds)
    out = sorted([[c["name"], c["type"], str(c["miss"]), pct(c["miss"], len(ds.rows))] for c in p],
                 key=lambda r: -float(r[3].rstrip("%") or 0))
    worst = max(p, key=lambda c: c["missRate"])
    total_miss = sum(c["miss"] for c in p)
    cells = len(ds.rows) * len(ds.columns)
    if worst["missRate"] > 0.35:
        advice = (f"缺失最严重的是 **{worst['name']}**，缺了 {pct(worst['miss'], len(ds.rows))}。"
                  "超过三成的列一般不建议硬填——要么查上游为什么没采到，要么在分析时直接排除，硬填会把噪声当成事实。")
    else:
        advice = "缺失率都不算高，可以按列决定策略：数值列用中位数填（比均值抗离群），类别列用「未知」单独成一类。"
    md = ("空字符串、`N/A`、`null`、`无` 这几种写法都按缺失算——"
          "如果只用 `isna()`，字符串形式的 `N/A` 会被当成正常值混进去。\n\n" + advice)
    return payload(
        "缺失值分析", md,
        kpis=[("缺失单元格", fmt(total_miss)),
              ("有缺失的列", fmt(sum(1 for c in p if c["miss"] > 0))),
              ("最严重列", worst["name"] if worst["miss"] else "无"),
              ("整体完整度", f"{100 - total_miss / max(1, cells) * 100:.1f}%")],
        table=df_from(["字段", "类型", "缺失条数", "缺失率"], out, limit=12),
        code=("# 把各种伪缺失统一成真正的 NaN\n"
              "df = df.replace(['N/A', 'null', '无', '未知', ''], pd.NA)\n\n"
              "print(df.isna().sum())        # 每列缺多少\n"
              "print(df.isna().mean())       # 每列缺失率\n\n"
              "# 数值列用中位数填，类别列填「未知」\n"
              "for col in df.select_dtypes('number'):\n"
              "    df[col] = df[col].fillna(df[col].median())\n"
              "for col in df.select_dtypes('object'):\n"
              "    df[col] = df[col].fillna('未知')"),
    )


def h_outlier(ds: Dataset):
    p = [c for c in profile(ds) if c["type"] == "数值" and len(c["nums"]) > 3]
    if not p:
        return payload("异常值检测", "这张表里没有可用的数值列，没法算异常值。换个数据集试试。")

    rows_out = []
    for c in p:
        s = sorted(c["nums"])
        q1, q3 = quantile(s, 0.25), quantile(s, 0.75)
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        iqr_out = sum(1 for v in c["nums"] if v < low or v > high)
        mean = sum(c["nums"]) / len(c["nums"])
        sd = math.sqrt(sum((v - mean) ** 2 for v in c["nums"]) / len(c["nums"])) or 1
        z_out = sum(1 for v in c["nums"] if abs((v - mean) / sd) > 3)
        rows_out.append([c["name"], fmt(q1), fmt(q3), fmt(low), fmt(high),
                         str(iqr_out), str(z_out), fmt(max(c["nums"]))])

    total = sum(int(r[5]) for r in rows_out)
    worst = max([[r[0], int(r[5])] for r in rows_out], key=lambda x: x[1])[0]
    md = ("两种方法交叉验证：**IQR** 用四分位距划边界（Q1−1.5IQR ~ Q3+1.5IQR），对偏态分布更稳；"
          "**Z-score** 看偏离均值超过 3 个标准差的点，对正态分布敏感。\n\n"
          "两者数量差得多，说明数据是**偏态**的——这正是只用均值判断会出错的原因。"
          "找到异常点不代表要删，先判断它是录入错误还是真实的极端业务（比如真的有一笔 12800 的大单）。")
    return payload(
        "异常值检测", md,
        kpis=[("数值列", str(len(p))), ("IQR 判定异常", fmt(total)),
              ("异常最多", worst), ("检测方法", "IQR + Z")],
        table=df_from(["字段", "Q1", "Q3", "下界", "上界", "IQR异常数", "Z>3 个数", "最大值"],
                      rows_out, limit=10),
        note="处理异常一般三个方向：删除、截尾（把超界的拉回边界）、单独标记成一列异常标志位。",
        code=("for col in df.select_dtypes('number'):\n"
              "    q1, q3 = df[col].quantile([0.25, 0.75])\n"
              "    iqr = q3 - q1\n"
              "    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr\n"
              "    out = df[(df[col] < low) | (df[col] > high)]\n"
              "    print(col, '异常', len(out), '界限', round(low, 2), round(high, 2))\n\n"
              "# Z-score 版本\n"
              "z = (df[col] - df[col].mean()) / df[col].std()\n"
              "print('Z>3:', (z.abs() > 3).sum())"),
    )


def h_wordfreq(ds: Dataset):
    tc = text_column(ds)
    if not tc:
        return no_text_column(ds)
    avg = avg_text_len(ds, tc)
    if avg < 8 and ds.kind != "text":
        return short_text_hint(ds, tc, avg, "词频统计")

    text = "\n".join(str(r[tc["index"]] or "") for r in ds.rows)
    wf = word_freq(text, 15)
    top3 = "、".join(f"「{w['label']}」{w['value']} 次" for w in wf["list"][:3])
    md = (f"分的是 **{tc['name']}** 这一列。流程是：先只保留汉字、字母、数字（标点会把「的，」这种混进词频）→ "
          "分词 → 去掉停用词和单字 → 统计。\n\n"
          f"出现最多的三个词是 {top3}，基本能看出这批文本在讲什么。")
    chart_df = pd.DataFrame(wf["list"])
    blueprint = {"kind": "bar", "title": "高频词 TOP15（次数）", "df": chart_df, "x": "value", "y": "label"}
    return payload(
        "词频统计", md,
        kpis=[("原始词数", fmt(wf["totalTokens"])), ("去停用词后", fmt(wf["validTokens"])),
              ("不同词", fmt(wf["unique"])), ("文本列", tc["name"])],
        charts=[blueprint],
        note="只数次数会被长文本带偏，更严谨的做法是 TF-IDF：把「在很多文档里都出现」的词的权重压下去。",
        code=("import jieba\nfrom collections import Counter\n\n"
              "text = df['" + tc['name'] + "'].astype(str).str.cat(sep=' ')\n"
              "text = re.sub(r'[^\\u4e00-\\u9fa5a-zA-Z0-9]', ' ', text)   # 只留有效字符\n"
              "words = [w for w in jieba.lcut(text) if w.strip() and w not in stopwords and len(w) > 1]\n\n"
              "for w, n in Counter(words).most_common(15):\n"
              "    print(w, n)"),
    )


def analyze_senti_text(raw: str):
    lines = [s.strip() for s in re.split(r"\n+", raw) if s.strip()]
    if not lines:
        return payload("情感分析", "输入框是空的，先粘一段文本进来再分析。")

    items = []
    for t in lines:
        d = sentiment_detail(t)
        d["text"] = t
        items.append(d)

    if len(items) == 1:
        d = items[0]
        pos_hit = sum(1 for h in d["hits"] if h["polarity"] > 0)
        neg_word_hit = sum(1 for h in d["hits"] if h["polarity"] < 0)
        neg_hit = sum(1 for h in d["hits"] if h["negated"])
        int_hit = sum(1 for h in d["hits"] if h["intensify"])

        if d["hits"]:
            tags = " ".join(
                f"`{h['word']}{'⁻' if h['negated'] else ''}{'↑' if h['intensify'] else ''}`"
                for h in d["hits"])
            explain = f"正向词 {pos_hit} 个、负向词 {neg_word_hit} 个"
            if neg_hit:
                explain += f"；其中 {neg_hit} 处前面有否定词，极性已翻转并按 0.85 折算"
            if int_hit:
                explain += f"；另有 {int_hit} 处程度副词，权重已按倍数调整"
        else:
            tags = "没有命中任何情感词"
            explain = "这句话里一个情感词都没匹配到，没有证据时只能给 0.5（中性），不硬猜"

        md = (f"命中情感词：{tags}\n\n{explain}。标签后面的 ⁻ 表示被否定词翻转，↑ 表示被程度副词加重。")
        return payload(
            "情感分析", md,
            kpis=[("情感分", f"{d['score']:.3f}"), ("判定", d["label"]),
                  ("命中情感词", str(len(d["hits"]))), ("原始得分", f"{d['raw']:.2f}")],
            note="判定线：≥0.60 正面，≤0.40 负面，中间算中性。",
            code=("from snownlp import SnowNLP\n"
                  f"print(SnowNLP('{d['text'][:24]}').sentiments)   # 0~1 的情感分"),
        )

    pos = sum(1 for x in items if x["score"] >= 0.6)
    neg = sum(1 for x in items if x["score"] <= 0.4)
    neu = len(items) - pos - neg
    avg = sum(x["score"] for x in items) / len(items)
    worst = min(items, key=lambda x: x["score"])
    md = (f"按换行切成 **{len(items)} 条**，每条单独打分。整体平均 {avg:.3f}，"
          + ("偏正面" if avg >= 0.55 else ("偏负面" if avg <= 0.45 else "接近中性")) + "。\n\n"
          f"负面最多的一条是：「{worst['text'][:40]}」")
    rows = [[x["text"][:34] + "…" if len(x["text"]) > 34 else x["text"],
             f"{x['score']:.3f}", x["label"]] for x in items]
    return payload(
        f"情感分析（{len(items)} 条）", md,
        kpis=[("正面", str(pos)), ("中性", str(neu)), ("负面", str(neg)), ("平均分", f"{avg:.3f}")],
        table=df_from(["原文", "情感分", "判定"], rows, limit=20),
        note="一次粘多条时，每条一行——这比逐条粘贴快得多。",
        code=("texts = [line.strip() for line in 文本.split('\\n') if line.strip()]\n"
              "scores = [SnowNLP(t).sentiments for t in texts]\n"
              "print('正面', sum(s >= 0.6 for s in scores), '负面', sum(s <= 0.4 for s in scores))"),
    )


def h_sentiment(ds: Dataset):
    tc = text_column(ds)
    if not tc:
        return no_text_column(ds)
    avg = avg_text_len(ds, tc)
    if avg < 10 and ds.kind != "text":
        return short_text_hint(ds, tc, avg, "情感分析")

    scored = []
    for r in ds.rows:
        txt = str(r[tc["index"]] or "")
        if txt.strip():
            scored.append({"text": txt, "score": sentiment_score(txt)})

    pos = sum(1 for x in scored if x["score"] >= 0.6)
    neu = sum(1 for x in scored if 0.4 < x["score"] < 0.6)
    neg = sum(1 for x in scored if x["score"] <= 0.4)
    avg_score = sum(x["score"] for x in scored) / max(1, len(scored))

    agree_line = ""
    score_idx = next((i for i, c in enumerate(ds.columns) if re.search(r"评分|星级|分数|rating", c, re.I)), -1)
    if score_idx >= 0:
        match = total = 0
        for r in ds.rows:
            s = to_num(r[score_idx])
            if s is None:
                continue
            pred = sentiment_label(sentiment_score(str(r[tc["index"]] or "")))
            truth = "正面" if s >= 4 else ("负面" if s <= 2 else "中性")
            total += 1
            if pred == truth:
                match += 1
        if total:
            agree_line = (f"\n\n拿表里的 **评分** 当人工标注对照：评分 ≥4 视为正面、≤2 视为负面、3 为中性，"
                          f"词典法的判定与评分一致的有 **{pct(match, total)}**（{match}/{total} 条）。"
                          "不一致的主要是带否定和转折的句子，比如「不算贵，但是真的不好用」"
                          "——词典法容易只看「不贵」就给正面。")

    samples = sorted(scored, key=lambda x: x["score"])[:3] + sorted(scored, key=lambda x: -x["score"])[:3]
    md = (f"给 {fmt(len(scored))} 条文本各打了一个 0~1 的分：**≥0.6 正面，≤0.4 负面，中间算中性**。"
          "方法是情感词典 + 否定词翻转 + 程度副词加权，纯规则、不联网。\n\n"
          f"整体偏{'正面' if avg_score >= 0.55 else ('负面' if avg_score <= 0.45 else '中性')}，"
          f"平均分 {avg_score:.3f}。" + agree_line)
    dist = pd.DataFrame([
        {"label": "正面", "value": pos}, {"label": "中性", "value": neu}, {"label": "负面", "value": neg}
    ])
    rows = [[x["text"][:30] + "…" if len(x["text"]) > 30 else x["text"],
             f"{x['score']:.3f}", sentiment_label(x["score"])] for x in samples]
    return payload(
        "情感分析", md,
        kpis=[("正面", fmt(pos)), ("中性", fmt(neu)), ("负面", fmt(neg)), ("平均分", f"{avg_score:.3f}")],
        table=df_from(["评价文本", "情感分", "判定"], rows, limit=6),
        charts=[{"kind": "pie", "title": "情感三档分布（条）", "df": dist, "x": "label", "y": "value"}],
        note="词典法的天花板就在否定和反讽上。要更准，要么换 SnowNLP / 预训练模型，要么把易错句整理成规则补进去。",
        code=("from snownlp import SnowNLP\n\n"
              "df['情感分'] = df['" + tc["name"] + "'].astype(str).apply(lambda t: SnowNLP(t).sentiments)\n"
              "df['判定'] = pd.cut(df['情感分'], [0, 0.4, 0.6, 1], labels=['负面', '中性', '正面'])\n\n"
              "print(df['判定'].value_counts())\n"
              "print('平均分', df['情感分'].mean().round(3))"),
    )


def parse_date(s: str):
    s = str(s).strip()
    m = re.match(r"^(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return date(y, mo, d)
        except ValueError:
            return None
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})\s", s)  # 带时分秒
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def auto_charts(ds: Dataset, want=None):
    p = profile(ds)
    num_cols = [c for c in p if c["type"] == "数值" and len(c["nums"]) > 2]
    date_col = next((c for c in p if c["type"] == "日期"), None)
    cat_col = next((c for c in p if c["type"] == "文本" and 1 < c["uniq"] <= 20), None)
    charts = []

    # 折线：日期 + 数值，按月汇总
    if date_col and num_cols and want in (None, "line"):
        main = next((c for c in num_cols if re.search(r"金额|销售额|流水|收入", c["name"])), num_cols[0])
        buckets = {}
        for r in ds.rows:
            d = parse_date(r[date_col["index"]])
            v = to_num(r[main["index"]])
            if d is None or v is None:
                continue
            k = f"{d.year % 100:02d}-{d.month:02d}"
            buckets[k] = buckets.get(k, 0) + v
        if buckets:
            data = pd.DataFrame({"月份": sorted(buckets), "汇总": [round(buckets[k], 2) for k in sorted(buckets)]})
            charts.append({"kind": "line", "title": f"{main['name']} 按月走势", "df": data,
                           "x": "月份", "y": "汇总"})

    # 饼图：类别列 + 数值求和（无合适数值就数条数）
    if cat_col and want in (None, "pie"):
        main = next((c for c in num_cols if re.search(r"金额|销售额|流水|收入", c["name"])), None)
        agg = {}
        for r in ds.rows:
            k = "(空)" if is_missing(r[cat_col["index"]]) else str(r[cat_col["index"]])
            v = to_num(r[main["index"]]) if main else None
            agg[k] = agg.get(k, 0) + (v if v is not None else 1)
        top = sorted(agg.items(), key=lambda kv: -kv[1])[:6]
        rest = sum(v for k, v in agg.items() if k not in dict(top))
        items = [{"label": k, "value": round(v, 2)} for k, v in top]
        if rest > 0:
            items.append({"label": "其他", "value": round(rest, 2)})
        charts.append({"kind": "pie",
                       "title": cat_col["name"] + (" 金额占比" if main else " 构成（条数）"),
                       "df": pd.DataFrame(items), "x": "label", "y": "value"})

    # 直方图：主数值列分布
    if num_cols and want in (None, "bar"):
        main = next((c for c in num_cols if re.search(r"金额|销售额|流水|收入", c["name"])), num_cols[0])
        vals = [v for v in main["nums"]]
        charts.append({"kind": "hist", "title": main["name"] + " 分布",
                       "df": pd.DataFrame({main["name"]: vals}), "x": main["name"], "y": None})

    # 散点：两列数值
    if len(num_cols) >= 2 and want in (None, "scatter"):
        a, b = num_cols[0], num_cols[1]
        pts = []
        for r in ds.rows:
            va, vb = to_num(r[a["index"]]), to_num(r[b["index"]])
            if va is not None and vb is not None:
                pts.append({a["name"]: va, b["name"]: vb})
        if len(pts) > 2:
            charts.append({"kind": "scatter", "title": f"{a['name']} ↔ {b['name']}",
                           "df": pd.DataFrame(pts), "x": a["name"], "y": b["name"]})

    return charts, num_cols


def h_chart(ds: Dataset, raw_text: str = ""):
    p = profile(ds)
    t = str(raw_text or "").lower()
    want = None
    if re.search(r"饼图|环形|占比|比例|构成", t):
        want = "pie"
    elif re.search(r"折线|趋势|走势|随时间|变化", t):
        want = "line"
    elif re.search(r"散点|关系|相关图", t):
        want = "scatter"
    elif re.search(r"柱状|条形|直方", t):
        want = "bar"

    charts, num_cols = auto_charts(ds, want)

    if not charts:
        cat_col = next((c for c in p if c["type"] == "文本" and 1 < c["uniq"] <= 20), None)
        if cat_col and want in (None, "pie"):
            agg = {}
            for r in ds.rows:
                k = "(空)" if is_missing(r[cat_col["index"]]) else str(r[cat_col["index"]])
                agg[k] = agg.get(k, 0) + 1
            items = sorted(agg.items(), key=lambda kv: -kv[1])[:8]
            return payload(
                "类别构成",
                f"这张表没有可用的数值列，改按 **{cat_col['name']}** 的条数看构成，取前 8 类。",
                charts=[{"kind": "pie", "title": cat_col["name"] + " 构成（条数）",
                         "df": pd.DataFrame(items, columns=["label", "value"]), "x": "label", "y": "value"}],
                note="有数值列的话，饼图会按数值求和，而不只是数条数。",
                code="print(df['" + cat_col["name"] + "'].value_counts().head(8))",
            )
        if want:
            name_cn = {"pie": "饼图", "line": "折线图", "scatter": "散点图", "bar": "柱状图"}[want]
            return payload(
                "这张表画不出你要的图",
                f"「{name_cn}」需要的数据类型这张表里没有：\n\n"
                "饼图要一列类别 + 一列数值；折线要一列日期 + 一列数值；散点要两列数值。"
                f"**{ds.name}** 缺其中一样。",
                note="换「订单明细_脏」（有日期、金额、城市）或「销售流水_异常」试试。",
            )
        return payload("画图", "这张表里既没有能画的数值列，也没有合适的类别列。")

    names = []
    for c in charts:
        names.append({"pie": "饼图", "line": "折线图", "scatter": "散点图", "hist": "直方图"}[c["kind"]])

    kpis = []
    if num_cols:
        main = next((c for c in num_cols if re.search(r"金额|销售额|流水", c["name"])), num_cols[0])
        kpis = [("主指标", main["name"]), ("最大值", fmt(max(main["nums"])))]
    kpis += [("出图数", str(len(charts))), ("图型", " + ".join(names))]

    md = ("没有固定套用柱状图，而是先看字段类型再决定画什么：\n\n"
          "- 有**日期列** → 折线看时间趋势（按月汇总）\n"
          "- 有**类别列** → 饼图看构成占比（前 6 类，其余归「其他」）\n"
          "- 有**数值列** → 直方图看分布形状\n"
          "- 有**两列数值** → 散点看两者关系\n\n"
          f"这张表能同时支撑 {len(charts)} 张（{'、'.join(names)}），就一起画出来对照着看。")
    return payload(
        "自动选图", md, kpis=kpis, charts=charts,
        note="也可以直接点名：「画个饼图」「看趋势」「画散点」，我就只出那一张。",
        code=("# 折线：按时间重采样\n"
              "df.groupby(pd.Grouper(key='下单日期', freq='ME'))['金额'].sum().plot()\n\n"
              "# 饼图：占比\n"
              "df.groupby('城市')['金额'].sum().plot.pie(autopct='%.1f%%')\n\n"
              "# 散点：两个连续变量\n"
              "plt.scatter(df['单价'], df['金额'], alpha=.5)"),
    )


def h_corr(ds: Dataset):
    p = [c for c in profile(ds) if c["type"] == "数值" and len(c["nums"]) > 3]
    if len(p) < 2:
        return payload("相关性分析", "数值列少于 2 列，算不了相关系数。")

    header = ["字段"] + [c["name"] for c in p]
    matrix = []
    for a in p:
        row = [a["name"]]
        for b in p:
            n = sa = sb = saa = sbb = sab = 0.0
            for r in ds.rows:
                va, vb = to_num(r[a["index"]]), to_num(r[b["index"]])
                if va is None or vb is None:
                    continue
                n += 1
                sa += va
                sb += vb
                saa += va * va
                sbb += vb * vb
                sab += va * vb
            if n > 2:
                cov = sab / n - (sa / n) * (sb / n)
                sda = math.sqrt(max(0.0, saa / n - (sa / n) ** 2))
                sdb = math.sqrt(max(0.0, sbb / n - (sb / n) ** 2))
                r_val = cov / (sda * sdb) if sda and sdb else None
            else:
                r_val = None
            row.append(f"{r_val:.3f}" if r_val is not None else "-")
        matrix.append(row)

    best = None
    for i in range(len(p)):
        for j in range(i + 1, len(p)):
            try:
                r_val = float(matrix[i][j + 1])
            except ValueError:
                continue
            if best is None or abs(r_val) > abs(best[2]):
                best = (p[i]["name"], p[j]["name"], r_val)

    if best:
        strength = "强相关" if abs(best[2]) > 0.7 else ("中等相关" if abs(best[2]) > 0.4 else "弱相关")
        md = (f"**{best[0]}** 与 **{best[1]}** 的皮尔逊相关系数最高，r = {best[2]:.3f}，属于{strength}。")
    else:
        md = ""
    md += "\n\n相关系数只看线性关系，取值范围 −1~1，正负表示方向。相关不等于因果——两个都随时间增长的变量自然强相关，但它们之间没有因果关系。"

    return payload(
        "相关性分析", md,
        kpis=[("数值列", str(len(p))),
              ("最强相关", f"{best[0]} ↔ {best[1]}" if best else "-"),
              ("r 值", f"{best[2]:.3f}" if best else "-"),
              ("样本行", fmt(len(ds.rows)))],
        table=df_from(header, matrix, limit=10),
        code=("# 只对数值列算相关\nprint(df.corr(numeric_only=True).round(3))\n\n"
              "# 挑出和目标变量最相关的几个\n"
              "corr = df.corr(numeric_only=True)['金额'].sort_values(ascending=False)\n"
              "print(corr.head())"),
    )


def h_preview(ds: Dataset):
    return payload(
        "数据预览",
        "前 10 行原始数据，未做任何处理。空单元格是缺失值，能转成数字的列会在预览里自动右对齐。",
        table=df_from(ds.columns, ds.rows, limit=10),
        code=("print(df.head(10))\n"
              "print(df.sample(5))   # 随机抽 5 行，比 head 更容易看到问题"),
    )


def h_clean(ds: Dataset):
    steps = []
    n0 = len(ds.rows)

    converted = 0
    stage1 = []
    for r in ds.rows:
        line = []
        for v in r:
            if not is_missing(v) and re.match(r"^(n/a|null|无|未知|-)$", str(v).strip(), re.I):
                converted += 1
            line.append("" if is_missing(v) else v)
        stage1.append(line)
    steps.append(["统一伪缺失", f"{converted} 个 'N/A'/'null'/'无' 转成空值", n0])

    numeric_idx = [c["index"] for c in profile(ds) if c["type"] == "数值"]
    numeric_fixed = 0
    stage2 = []
    for r in stage1:
        line = []
        for i, v in enumerate(r):
            if i not in numeric_idx or is_missing(v):
                line.append(v)
                continue
            cleaned = re.sub(r"元|块", "", re.sub(r"[￥¥$,\s]", "", str(v)))
            if cleaned != str(v).strip():
                numeric_fixed += 1
            line.append(cleaned)
        stage2.append(line)
    steps.append(["金额去符号", f"{numeric_fixed} 个单元格去掉 ￥ 和千分位逗号", n0])

    seen = set()
    stage3 = []
    for r in stage2:
        k = "\x01".join(str(v) for v in r)
        if k not in seen:
            seen.add(k)
            stage3.append(r)
    steps.append(["删除重复行", f"{n0 - len(stage3)} 行完全重复被删除", len(stage3)])

    outlier_cells = 0
    tmp = Dataset("tmp", ds.columns, stage3, kind=ds.kind)
    for c in [c for c in profile(tmp) if c["type"] == "数值" and len(c["nums"]) > 3]:
        s = sorted(c["nums"])
        q1, q3 = quantile(s, 0.25), quantile(s, 0.75)
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        for r in stage3:
            v = to_num(r[c["index"]])
            if v is not None and (v < low or v > high):
                outlier_cells += 1
    steps.append(["标记异常值", f"{outlier_cells} 个单元格超出 IQR 边界（保留，待人工判断）", len(stage3)])

    rows_out = [[str(i + 1), s[0], s[1], str(s[2])] for i, s in enumerate(steps)]
    md = ("按四步走，每一步都留痕：**统一伪缺失 → 数值化 → 去重 → 标记异常**。"
          "顺序不能乱——先数值化才能正确算异常，先去重才能避免同一行被数两次。\n\n"
          "异常值只标记不删除，因为「看起来离谱」和「确实是错的」是两件事。")
    return payload(
        "一键清洗", md,
        kpis=[("原始行数", fmt(n0)), ("清洗后", fmt(len(stage3))),
              ("删除行数", fmt(n0 - len(stage3))), ("待判断异常", fmt(outlier_cells))],
        table=df_from(["步骤", "做了什么", "影响", "行数"], rows_out, limit=10),
        note="清洗完可以点「导出数据」把它存成 CSV，后面的分析都基于这份干净数据。",
        code=(f"df = pd.read_csv('{ds.name}', dtype=str)\n\n"
              "df = df.replace(['N/A', 'null', '无', '未知', ''], pd.NA)      # 1 统一伪缺失\n"
              "df['金额'] = (df['金额'].str.replace(r'[￥,元]', '', regex=True)\n"
              "                        .astype(float))                        # 2 数值化\n"
              "df = df.drop_duplicates()                                       # 3 去重\n\n"
              "q1, q3 = df['金额'].quantile([0.25, 0.75]); iqr = q3 - q1      # 4 标记异常\n"
              "df['金额异常'] = ~df['金额'].between(q1 - 1.5 * iqr, q3 + 1.5 * iqr)"),
    )


def compare_targets(selected, current_key):
    keys = list(selected) if selected else ([current_key] if current_key else [])
    out = []
    for k in keys:
        if k in DATASETS:
            ds = get_dataset(k)
            out.append({"key": k, "def": DATASETS[k], "ds": ds, "h": health(ds)})
    return out


def h_compare(selected, current_key):
    targets = compare_targets(selected, current_key)
    if not targets:
        return payload(
            "还没有可比的数据",
            "先在左侧**勾选一份或多份数据集**（卡片左侧的小方框），再让我对比。\n\n"
            "勾两份以上，我会把行数、缺失率、重复行、健康分摆在一起排个序，指出哪份最该先洗。",
            note="只有一份时也不是没用——那就是一份数据质量体检报告。",
        )

    rows = [[f"{t['def']['icon']} {t['def']['name']}",
             f"{fmt(t['h']['rows'])} × {t['h']['cols']}",
             pct(t["h"]["miss"], t["h"]["cells"]),
             f"{fmt(t['h']['dup'])} 行",
             f"{fmt(t['h']['bad'])} 行",
             str(t["h"]["score"]),
             "、".join(t["def"]["dirty"][:2])] for t in targets]

    ordered = sorted(targets, key=lambda t: t["h"]["score"])
    worst, best = ordered[0], ordered[-1]
    avg = round(sum(t["h"]["score"] for t in targets) / len(targets))
    one = len(targets) == 1

    charts = [
        {"kind": "bar", "title": "健康分对比（满分 100，越低越该先洗）",
         "df": pd.DataFrame([{"label": re.sub(r"\.(csv|txt)$", "", t["def"]["name"]),
                              "value": t["h"]["score"]} for t in targets]),
         "x": "value", "y": "label"},
        {"kind": "bar", "title": "缺失率对比（%）",
         "df": pd.DataFrame([{"label": re.sub(r"\.(csv|txt)$", "", t["def"]["name"]),
                              "value": round(t["h"]["missRate"] * 1000) / 10} for t in targets]),
         "x": "value", "y": "label"},
    ]

    if one:
        kpis = [("健康分", str(worst["h"]["score"])), ("缺失单元格", fmt(worst["h"]["miss"])),
                ("重复行", fmt(worst["h"]["dup"])), ("极端行", fmt(worst["h"]["bad"]))]
    else:
        kpis = [("对比份数", str(len(targets))), ("平均健康分", str(avg)),
                ("最低分", str(worst["h"]["score"])), ("最高分", str(best["h"]["score"]))]

    base_cols = targets[0]["ds"].columns
    same_shape = all(t["ds"].columns == base_cols for t in targets)

    md = ("评分看四件事：**缺失**（空单元格）、**重复**（完全重复行）、**极端值**（超 3 倍 IQR 的行）、"
          "**格式不统一**（数值里混着 ￥ / 元 / 万 / k / % ）。\n\n"
          "重复扣得最重——它会让后面每一个统计量都算两遍，比缺失更隐蔽。\n\n")
    if one:
        md += (f"**{worst['def']['name']}** 的健康分是 {worst['h']['score']} 分，"
               f"缺失 {pct(worst['h']['miss'], worst['h']['cells'])}、重复 {worst['h']['dup']} 行。")
    else:
        md += (f"**{worst['def']['name']}** 最该先洗（{worst['h']['score']} 分），"
               f"**{best['def']['name']}** 最干净（{best['h']['score']} 分），"
               f"相差 {best['h']['score'] - worst['h']['score']} 分。\n\n")
        if same_shape:
            md += "这几份表**列名完全一致**，可以直接说「合并勾选的表」，我把它们按行拼成一份再统一清洗。"
        else:
            md += ("这几份表**列名不一样**，只能比质量、不能硬拼——硬拼会出现"
                   "「这张表的金额跑进那张表的单价列」这种错位。")

    return payload(
        "数据质量体检" if one else "多表质量对比", md,
        kpis=kpis,
        table=df_from(["数据集", "行 × 列", "缺失率", "重复行", "极端行", "健康分", "主要脏点"], rows, limit=12),
        charts=charts,
        note="健康分只是个排序工具，不是说 70 分的数据不能用——先看你的分析对缺失和重复敏不敏感。",
        code=("# 一次给多份表做体检\n"
              "def audit(name, df):\n"
              "    cells = df.shape[0] * df.shape[1]\n"
              "    miss = df.isna().sum().sum() / cells\n"
              "    dup = df.duplicated().mean()\n"
              "    return {'file': name, '缺失率': round(miss, 3), '重复率': round(dup, 3),\n"
              "            '健康分': round(100 - miss * 130 - dup * 260)}\n\n"
              "pd.DataFrame([audit(n, pd.read_csv(n)) for n in files])"),
    )


def h_merge(selected, current_key):
    keys = list(selected)
    if len(keys) < 2:
        return payload(
            "合并至少需要两份表",
            f"现在勾了 **{len(keys)}** 份。在左侧点数据集前面的小方框，勾两份以上再让我合并。\n\n"
            "合并只对**结构相同**的表有意义，比如同一天两个门店的流水、上下两个月的订单。"
            "列名不一样的话，硬拼会把数据错位。",
            note="想先看它们结构差多少，说「对比这几份数据」。",
        )

    sets = [{"def": DATASETS[k], "ds": get_dataset(k)} for k in keys if k in DATASETS]
    base_cols = sets[0]["ds"].columns
    same_shape = all(s["ds"].columns == base_cols for s in sets)

    if not same_shape:
        all_cols = []
        for s in sets:
            for c in s["ds"].columns:
                if c not in all_cols:
                    all_cols.append(c)
        rows = [[c] + ["有" if c in s["ds"].columns else "✗" for s in sets] for c in all_cols[:14]]
        return payload(
            "这几份表结构不一样，不能直接合并",
            "直接按行往下堆，会出现「这张表的金额跑进那张表的单价列」这种错位，后面怎么算都是错的。\n\n"
            "两条路：① 只保留都有的列再合并；② 干脆只做质量对比，别合并。",
            kpis=[("勾选份数", str(len(sets))), ("列名总数", str(len(all_cols))), ("可合并", "否")],
            table=df_from(["列名"] + [re.sub(r"\.(csv|txt)$", "", s["def"]["name"]) for s in sets], rows, limit=14),
            note="如果只是想把两边的记录放一起看，用 pd.concat(..., join='outer') 也可以，但空出来的列会是 NaN。",
        )

    all_rows = []
    for s in sets:
        all_rows.extend([list(r) for r in s["ds"].rows])

    merged = Dataset("merged", base_cols, all_rows, f"合并_{len(sets)}份.csv", "🧩",
                     "table", sets[0]["ds"].textCol)
    st.session_state["merged_ds"] = merged
    st.session_state["current_key"] = "merged"

    h = health(merged)
    md = ("按行纵向拼接（相当于 pandas 的 `pd.concat`），列名一致，没有错位。\n\n"
          "现在这份合并表已经载入，接下来的概览、去重、画图都基于它。")
    if h["dup"]:
        md += (f"合并后出现 **{h['dup']} 行完全重复**——正常，说明几份表本来就有交叉记录，"
               "接着说「去重」就能清掉。")
    return payload(
        "合并完成", md,
        kpis=[("来源份数", str(len(sets))), ("合并后行数", fmt(len(merged.rows))),
              ("列数", str(len(merged.columns))), ("健康分", str(h["score"]))],
        table=df_from(merged.columns, merged.rows, limit=8),
        charts=[{"kind": "bar", "title": "各来源行数",
                 "df": pd.DataFrame([{"label": re.sub(r"\.(csv|txt)$", "", s["def"]["name"]),
                                      "value": len(s["ds"].rows)} for s in sets]),
                 "x": "value", "y": "label"}],
        note="合并只是把行堆起来，不会自动去重，也不会帮你对字段做统一——那是清洗该干的事。",
        code=("frames = [pd.read_csv(f, dtype=str) for f in files]\n"
              "df = pd.concat(frames, ignore_index=True)   # 纵向拼接，列名必须一致\n"
              "print(df.shape, df.duplicated().sum())      # 拼完先看重复"),
    )


def h_who():
    return payload(
        "我是数据分析智能体",
        "一个用 Streamlit 写的**数据分析小助手**，专门为这门课的作业做的。"
        "你把数据给我，用大白话提要求，我负责统计、清洗、分词、看情感、画图。\n\n"
        "原理不复杂：先把你这句话跟一组**同义词表**比对，判断你想做哪件事；"
        "再用对应的算法处理数据；最后把结论、表格、图表和对应的 pandas 代码一起给你看。\n\n"
        f"数据和计算都在本机 / 这个应用里完成，不依赖任何外部接口。"
        f"（数据是固定种子生成的，每次刷新完全一致；分词用的是 jieba，{'已加载' if HAS_JIEBA else '当前用内置词典兜底'}。）",
        kpis=[("能力", f"{len(INTENTS) - 4} 项"), ("内置数据集", str(len(DATASETS))),
              ("情感素材", f"{len(SENTI_CORPUS)} 份"), ("分析引擎", "pandas + jieba")],
    )


def h_help():
    return payload(
        "我能做的事",
        "直接用大白话说就行，不用记指令。下面这些说法都能听懂（同义词会自动匹配）：\n\n"
        "| 想做的事 | 可以这么说 |\n| --- | --- |\n"
        "| 看表多大 | 这表多少行 / 数据概览 / 长什么样 |\n"
        "| 去重 | 把重复的去掉 / 删掉重复行 |\n"
        "| 缺失 | 哪里有空值 / 缺失情况 |\n"
        "| 异常 | 找异常值 / 有没有离谱的数 |\n"
        "| 词频 | 统计高频词 / 哪些词出现最多 |\n"
        "| 情感 | 分析情感倾向 / 好评率怎么样 |\n"
        "| 画图 | 画个饼图 / 看趋势 / 画散点 |\n"
        "| 相关性 | 这几个指标有关系吗 |\n"
        "| 清洗 | 一键清洗 / 帮我洗干净 |\n"
        "| 对比合并 | 对比这几份 / 把这两份合并 |\n\n"
        "一句话里说两件事也行，比如「先清洗再统计高频词」——我会按你说的顺序执行。",
        kpis=[("意图类型", str(len(INTENTS))), ("示例数据集", str(len(DATASETS))),
              ("支持多选对比", "是"), ("多语言", "中文优先")],
    )


def h_greet():
    return payload("你好", "我在。左侧勾一个数据集，然后直接用大白话提要求就行，比如「这表多少行」「把重复的清掉」。",
                   note="不确定能问什么，就说「你能干什么」。")


def h_thanks():
    return payload("不客气", "还想看别的分析，直接说就行。换数据集就点左侧另一个卡片。")


def no_text_column(ds: Dataset):
    return payload(
        "没有可分析的文本列",
        f"**{ds.name}** 里没有长度足够的文本列——所有列要么是数字、要么很短（比如城市名），"
        "分词和情感分析都做不了。\n\n换「产品评价_200条」「新闻稿_纯文本」或「商品短评」再试。",
    )


def short_text_hint(ds: Dataset, tc: dict, avg: float, what: str):
    return payload(
        f"这列太短，不适合{what}",
        f"**{tc['name']}** 这一列平均只有 {avg:.1f} 个字，多是名称类的短标签，{what}得不到有意义的结果。\n\n"
        "换「产品评价_200条」「新闻稿_纯文本」这类长文本数据试试；也可以切到右侧「情感分析」页签直接粘一段话。",
        note="短文本（比如「武汉」「已签收」）做词频只会得到一堆单字。",
    )


MULTI_INTENTS = ("compare", "merge")


def answer(ds, intent_id: str, raw: str):
    if intent_id == "who":
        return h_who()
    if intent_id == "help":
        return h_help()
    if intent_id == "greet":
        return h_greet()
    if intent_id == "thanks":
        return h_thanks()
    if intent_id == "compare":
        return h_compare(st.session_state.get("selected", []), st.session_state.get("current_key"))
    if intent_id == "merge":
        return h_merge(st.session_state.get("selected", []), st.session_state.get("current_key"))

    if ds is None:
        return payload("还没有载入数据", "先在左侧勾一个数据集（点前面的小方框就会立即载入）。",
                       note="也可以切到「情感分析」页签，直接粘一段话做情感分析，那里不需要数据集。")

    handlers = {
        "overview": h_overview, "textstat": h_textstat, "dedup": h_dedup, "missing": h_missing,
        "outlier": h_outlier, "wordfreq": h_wordfreq, "sentiment": h_sentiment,
        "corr": h_corr, "preview": h_preview, "clean": h_clean,
    }
    if intent_id == "chart":
        return h_chart(ds, raw)
    fn = handlers.get(intent_id)
    if fn:
        return fn(ds)
    return payload("没太听懂", "换一种说法试试，或者说「你能干什么」看看我支持哪些分析。")


def process(text: str):
    """把一句话变成 payload，并带上识别到的意图信息。"""
    rec = recognize(text)
    if not rec:
        return payload(
            "没太听懂这句话",
            "我靠同义词匹配理解需求，这句话里没找到能对应的动作。\n\n"
            "试试：「数据概览」「把重复的去掉」「看看缺失值」「画个饼图看城市占比」「统计高频词」。",
            note="说「你能干什么」可以看到全部能力。",
        )

    ds = current_dataset()
    first = answer(ds, rec["intent"]["id"], text)

    blocks = [first]
    if rec.get("second"):
        blocks.append(answer(ds, rec["second"]["intent"]["id"], text))

    for b in blocks:
        b["sub"] = f"识别意图 {rec['intent']['name']}　匹配关键词 " + " ".join(rec["hits"][:4]) + f"　得分 {rec['score']}"
    if len(blocks) > 1:
        for i, b in enumerate(blocks):
            b["title"] = f"第 {i + 1} 步 / 共 {len(blocks)} 步 · {b['title']}"
    return {"blocks": blocks}


# ============================================================
# 7. 会话状态
# ============================================================


def current_dataset():
    key = st.session_state.get("current_key")
    if not key:
        return None
    if key == "merged":
        return st.session_state.get("merged_ds")
    if key == "upload":
        return st.session_state.get("uploaded_ds")
    if key in DATASETS:
        return get_dataset(key)
    return None


def init_state():
    if "inited" in st.session_state:
        return
    st.session_state.inited = True
    st.session_state.selected = ["orders"]
    st.session_state.current_key = "orders"
    st.session_state.history = []
    st.session_state.pending = None
    st.session_state.senti_input = ""
    st.session_state.merged_ds = None
    st.session_state.uploaded_ds = None
    for key in DATASETS:
        st.session_state[f"cb_{key}"] = key == "orders"

    st.session_state.history.append({
        "role": "bot",
        "payload": {"blocks": [payload(
            "你好，我是数据分析智能体",
            f"左侧有 **{len(DATASETS)} 个示例数据集**，点一下前面的小方框就立即载入，取消勾选就卸载；"
            "勾两份以上还能「质量对比」和「合并」。每份数据右上角标着**健康分**，分越低说明缺得越多、重复越多。\n\n"
            "载入之后直接用大白话提要求，比如「帮我统计这张表有多少行」「把重复的数据去掉」"
            "「画个饼图看城市占比」「统计评价里的高频词」。\n\n"
            "要给某段话做情感分析，切到 **「情感分析」** 页签：粘一段文本，或者点一条例子自动填入，再点分析。",
            kpis=[("示例数据集", str(len(DATASETS))), ("分析能力", f"{len(INTENTS) - 4} 项"),
                  ("支持多选", "是")],
            note="所有数据都是用固定随机种子生成的，刷新后完全一致；真实数据可以从左侧「上传自己的 CSV」导入。",
        )]},
    })


def toggle_dataset(key: str):
    """勾上就载入，取消勾选就卸载——和前端版保持一致。"""
    on = st.session_state.get(f"cb_{key}", False)
    selected = list(st.session_state.selected)
    if on:
        if key not in selected:
            if len(selected) >= 6:
                st.session_state[f"cb_{key}"] = False
                st.session_state.toast_msg = "最多同时勾 6 份，先取消一份再选"
                return
            selected.append(key)
        st.session_state.selected = selected
        st.session_state.current_key = key
    else:
        if key in selected:
            selected.remove(key)
        st.session_state.selected = selected
        if st.session_state.current_key == key:
            st.session_state.current_key = selected[-1] if selected else None


VIEW_CHAT = "💬 对话"
VIEW_PREVIEW = "🔍 数据预览"
VIEW_SENTI = "😊 情感分析"


def queue(text: str):
    """按钮 / 快捷指令 → 排队一句话，并自动切回对话页。"""
    st.session_state.pending = text
    st.session_state.view = VIEW_CHAT


def clear_all():
    for key in DATASETS:
        st.session_state[f"cb_{key}"] = False
    st.session_state.selected = []
    st.session_state.current_key = None
    st.session_state.merged_ds = None
    st.session_state.uploaded_ds = None


def fill_senti(text: str):
    st.session_state.senti_input = text


def fill_corpus(ckey: str):
    _, rows_ = SENTI_CORPUS[ckey]["build"]()
    st.session_state.senti_input = "\n".join(r[0] for r in rows_)


def goto_senti():
    st.session_state.view = VIEW_SENTI


# ============================================================
# 8. 图表渲染
# ============================================================


def render_chart(spec: dict):
    kind = spec["kind"]
    df = spec["df"]
    title = spec.get("title", "")

    if title:  # 标题用 caption 画，跟随主题配色，也不占图内空间
        st.caption(title)

    if kind == "pie":
        pdf = df.copy()
        total = float(pdf[spec["y"]].sum()) or 1.0
        pdf["_pct"] = pdf[spec["y"]] / total
        base = alt.Chart(pdf).encode(
            theta=alt.Theta(field=spec["y"], type="quantitative", stack=True)
        )
        arc = base.mark_arc(innerRadius=58, outerRadius=112).encode(
            color=alt.Color(field=spec["x"], type="nominal",
                            legend=alt.Legend(title=None, orient="right", labelLimit=140)),
            tooltip=[alt.Tooltip(field=spec["x"], type="nominal", title=spec["x"]),
                     alt.Tooltip(field=spec["y"], type="quantitative", title=spec["y"], format=",.1f"),
                     alt.Tooltip(field="_pct", type="quantitative", title="占比", format=".1%")],
        )
        label = base.mark_text(radius=138, fontSize=11, color="#a9bdd8").encode(
            text=alt.Text(field="_pct", type="quantitative", format=".0%")
        )
        chart = (arc + label).properties(height=320)
    elif kind == "line":
        chart = (
            alt.Chart(df)
            .mark_line(point=True, strokeWidth=2.4)
            .encode(
                x=alt.X(field=spec["x"], type="nominal", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y(field=spec["y"], type="quantitative", title=None),
                tooltip=[alt.Tooltip(field=spec["x"], type="nominal", title=spec["x"]),
                         alt.Tooltip(field=spec["y"], type="quantitative", title=spec["y"], format=",.1f")],
            )
            .properties(height=280)
        )
    elif kind == "scatter":
        chart = (
            alt.Chart(df)
            .mark_circle(size=48, opacity=0.6, color="#4f8cff")
            .encode(
                x=alt.X(field=spec["x"], type="quantitative", title=spec["x"]),
                y=alt.Y(field=spec["y"], type="quantitative", title=spec["y"]),
            )
            .properties(height=280)
        )
    elif kind == "hist":
        chart = (
            alt.Chart(df)
            .mark_bar(color="#4f8cff", opacity=0.9)
            .encode(
                x=alt.X(field=spec["x"], type="quantitative", bin=alt.Bin(maxbins=18), title=spec["x"]),
                y=alt.Y("count()", type="quantitative", title="条数"),
            )
            .properties(height=280)
        )
    else:  # bar：横向条形，x 是数值，y 是类别
        chart = (
            alt.Chart(df)
            .mark_bar(cornerRadiusEnd=4, size=20)
            .encode(
                x=alt.X(field=spec["x"], type="quantitative", title=None),
                y=alt.Y(field=spec["y"], type="nominal", sort="-x", title=None,
                        axis=alt.Axis(labelLimit=160)),
                tooltip=[alt.Tooltip(field=spec["y"], type="nominal", title="项"),
                         alt.Tooltip(field=spec["x"], type="quantitative", title="数值", format=",.1f")],
            )
            .properties(height=max(200, 26 * len(df)))
        )
    st.altair_chart(chart, width="stretch")


def render_payload(p: dict):
    if p.get("sub"):
        st.caption(p["sub"])
    if p.get("title"):
        st.markdown(f"#### {p['title']}")
    if p.get("kpis"):
        cols = st.columns(len(p["kpis"]))
        for col, (label, value) in zip(cols, p["kpis"]):
            col.metric(label, value)
    if p.get("md"):
        st.markdown(p["md"])
    if p.get("table") is not None:
        st.dataframe(p["table"], width="stretch", hide_index=True)
    charts = p.get("charts") or []
    if charts:
        if len(charts) == 1:
            # 饼图不需要占满整行，给个舒服的宽度；其它图铺满
            if charts[0]["kind"] == "pie":
                left, _ = st.columns([3, 2])
                with left:
                    render_chart(charts[0])
            else:
                render_chart(charts[0])
        else:
            for start in range(0, len(charts), 3):
                group = charts[start:start + 3]
                cols = st.columns(len(group))
                for col, spec in zip(cols, group):
                    with col:
                        render_chart(spec)
    if p.get("note"):
        st.info(p["note"], icon="💡")
    if p.get("code"):
        with st.expander("对应的 pandas 代码"):
            st.code(p["code"], language="python")


# ============================================================
# 9. 页面
# ============================================================

init_state()

if st.session_state.get("toast_msg"):
    st.toast(st.session_state.toast_msg)
    st.session_state.toast_msg = None

# 排队的那句话先算完，再往下渲染历史，保证新消息紧跟上下文
if st.session_state.get("pending"):
    _text = st.session_state.pending
    st.session_state.pending = None
    st.session_state.history.append({"role": "user", "text": _text})
    st.session_state.history.append({"role": "bot", "payload": process(_text)})

# ---------- 侧边栏：数据集 ----------
with st.sidebar:
    st.markdown("### 📊 数据分析智能体")
    st.caption("说人话，它帮你统计、去重、清异常、分词、看情感。")

    st.markdown("**示例数据集**")
    st.caption(f"勾上就载入，取消勾选即卸载 · 最多 6 份 · 已选 {len(st.session_state.selected)} 份")

    for key, meta in DATASETS.items():
        h = health_of(key)
        level = "🟢" if h["score"] >= 75 else ("🟡" if h["score"] >= 50 else "🔴")
        st.checkbox(
            f"{meta['icon']} {meta['name']}  \n"
            f"{level} {h['rows']} 行 × {h['cols']} 列 · 健康分 {h['score']}",
            key=f"cb_{key}",
            on_change=toggle_dataset,
            args=(key,),
            help=meta["desc"],
        )

    c1, c2, c3 = st.columns(3)
    c1.button("质量对比", width="stretch", disabled=len(st.session_state.selected) == 0,
              on_click=queue, args=("对比这几份数据",))
    c2.button("合并", width="stretch", disabled=len(st.session_state.selected) < 2,
              on_click=queue, args=("把勾选的表合并",))
    c3.button("清空", width="stretch", on_click=clear_all)

    uploaded = st.file_uploader("上传自己的 CSV", type=["csv", "txt"])
    if uploaded is not None and st.session_state.get("upload_name") != uploaded.name:
        try:
            raw = uploaded.getvalue().decode("utf-8-sig", errors="replace")
            lines = [ln for ln in raw.splitlines() if ln.strip()]
            delim = "\t" if (lines and "\t" in lines[0]) else ","
            import csv
            import io

            rows = list(csv.reader(io.StringIO(raw), delimiter=delim))
            if rows:
                header = rows[0]
                body = [r + [""] * (len(header) - len(r)) for r in rows[1:]]
                st.session_state.uploaded_ds = Dataset(
                    "upload", header, body, uploaded.name, "📤", "table",
                    header[0] if header else None)
                st.session_state.current_key = "upload"
                st.session_state.upload_name = uploaded.name
                st.toast(f"已载入 {uploaded.name}")
                st.rerun()
        except Exception as exc:  # pragma: no cover
            st.error(f"读取失败：{exc}")

    st.divider()
    st.button("😊 情感分析（单独输入框）", width="stretch", on_click=goto_senti)
    st.caption("数据由固定随机种子生成，每次刷新结果一致")

# ---------- 顶栏 ----------
ds_now = current_dataset()
st.markdown("### 🤖 数据分析智能体")
if ds_now:
    st.caption(f"当前数据集：**{ds_now.icon} {ds_now.name}** · "
               f"{len(ds_now.columns)} 列 × {len(ds_now.rows)} 行")
else:
    st.caption("当前数据集：**未载入** —— 在左侧勾一个就会立即载入")

if st.session_state.current_key == "merged" and ds_now:
    st.caption("🧩 这是合并后的数据，后续分析都基于它")

view = st.radio("视图", [VIEW_CHAT, VIEW_PREVIEW, VIEW_SENTI],
                horizontal=True, label_visibility="collapsed", key="view")

# ---------- 对话 ----------
if view == VIEW_CHAT:
    for item in st.session_state.history:
        if item["role"] == "user":
            with st.chat_message("user"):
                st.markdown(item["text"])
        else:
            with st.chat_message("assistant", avatar="🤖"):
                for block in item["payload"]["blocks"]:
                    render_payload(block)

    st.markdown("**可以这么问**")
    chips = ["你是谁", "你能干什么", "数据概览", "对比这几份数据", "合并勾选的表",
             "把重复的数据去掉", "看看缺失值", "找出异常值", "画个饼图看占比",
             "看看趋势变化", "画张散点图", "统计高频词", "分析情感倾向",
             "看相关性", "一键清洗"]
    for start in range(0, len(chips), 5):
        cols = st.columns(5)
        for col, label in zip(cols, chips[start:start + 5]):
            col.button(label, key=f"chip_{label}", width="stretch",
                       on_click=queue, args=(label,))

# ---------- 数据预览 ----------
elif view == VIEW_PREVIEW:
    if not ds_now:
        st.info("还没有载入数据。左侧勾一个数据集就会立即载入。")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("行数", fmt(len(ds_now.rows)))
        c2.metric("列数", str(len(ds_now.columns)))
        hp = health(ds_now)
        c3.metric("健康分", str(hp["score"]))
        c4.metric("完全重复行", str(hp["dup"]))

        st.markdown(f"**{ds_now.icon} {ds_now.name}**")
        st.caption(ds_now.desc)

        st.markdown("**已埋的脏点**")
        st.markdown(" ".join(f"`{d}`" for d in ds_now.dirty) or "—")

        st.markdown("**字段**")
        st.markdown(" ".join(f"`{c}`" for c in ds_now.columns))

        st.markdown("**数据预览（前 8 行）**")
        st.dataframe(df_from(ds_now.columns, ds_now.rows, limit=8),
                     width="stretch", hide_index=True)
        st.caption(f"仅显示前 8 行，共 {len(ds_now.rows)} 行。切换到「对话」页签，说「数据预览」可以看前 10 行。")

# ---------- 情感分析 ----------
else:
    st.markdown("**给一段文本做情感分析**")
    st.caption("粘一段话，或者点下面的例子自动填入。多行文本会按行拆成多条，逐条打分后汇总。")

    st.text_area("要分析的文本", key="senti_input", height=140,
                 placeholder="例：物流很快，包装完好，东西比想象的好，推荐购买")

    st.markdown("**单句例子（点一下自动填入）**")
    samples = [
        "物流很快，包装完好，东西比我想象的还好，推荐购买",
        "质量真不错，用了一周没出问题，性价比很高，会回购",
        "东西一般吧，能用，没什么特别的",
        "收到就有划痕，做工粗糙，很失望",
        "不算贵，但是真的不好用，退货了",
        "没有想象中差，但也谈不上好，一般般",
        "客服说没问题，实际根本用不了，太坑了",
        "外观不错，可惜质量不行，用了三天就卡",
    ]
    scols = st.columns(4)
    for i, s in enumerate(samples):
        scols[i % 4].button(s[:14] + ("…" if len(s) > 14 else ""), key=f"smp_{i}",
                            width="stretch", help=s, on_click=fill_senti, args=(s,))

    st.markdown("**素材库（整份填入）**")
    c1, c2 = st.columns(2)
    for col, (ckey, meta) in zip((c1, c2), SENTI_CORPUS.items()):
        with col:
            _, rows_ = meta["build"]()
            st.markdown(f"{meta['icon']} **{meta['name']}**")
            st.caption(meta["desc"])
            st.button(f"全部填入（{len(rows_)} 条）", key=f"corpus_{ckey}", width="stretch",
                      on_click=fill_corpus, args=(ckey,))

    if st.button("开始分析", type="primary"):
        with st.chat_message("assistant", avatar="🤖"):
            render_payload(analyze_senti_text(st.session_state.get("senti_input", "")))

# ---------- 底部输入（只在对话视图出现，避免遮住其它页内容） ----------
prompt = None
if view == VIEW_CHAT:
    prompt = st.chat_input("用大白话说就行，例：这表多少行 / 把重复的清掉 / 画个饼图看占比")

if prompt:
    st.session_state.history.append({"role": "user", "text": prompt})
    st.session_state.history.append({"role": "bot", "payload": process(prompt)})
    st.rerun()
