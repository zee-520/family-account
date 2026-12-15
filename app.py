import streamlit as st
import pandas as pd
from datetime import date
from supabase import create_client

# ========== 这里改成你自己的值 ==========
SUPABASE_URL = "https://mzmlafpwtkcsracpaomi.supabase.co"   # ← 改成你的URL
SUPABASE_KEY = "sb_publishable_4WNMBEZgEKyu7sku8BSXAQ_RJRGPruU"                    # ← 改成你的key
# =======================================

db = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="家庭记账本", page_icon="💰")

# 自动刷新（每3秒）
#from streamlit_autorefresh import st_autorefresh
#st_autorefresh(interval=3000, limit=None, key="refresh")

def get_opening():
    r = db.table("config").select("value").eq("key", "opening").execute()
    return float(r.data[0]["value"]) if r.data else 0.0

def set_opening(v):
    db.table("config").update({"value": str(v)}).eq("key", "opening").execute()

# ===== 侧边栏：设置期初余额 =====
with st.sidebar:
    st.header("⚙️ 设置")
    opening = get_opening()
    new_opening = st.number_input("期初余额", value=opening, step=100.0)
    if st.button("保存期初余额"):
        set_opening(new_opening)
        st.success("已保存 ✓")

# ===== 录入区 =====
st.title("💰 家庭记账本")
st.caption("家人共享 · 实时同步")

with st.form("add", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        who = st.text_input("👤 记录人", placeholder="如：爸爸")
        rtype = st.selectbox("📋 类型", ["支出", "收入"])
    with col2:
        amount = st.number_input("💵 金额", min_value=0.01, step=1.0)
        rdate = st.date_input("📅 日期", value=date.today())
    category = st.selectbox("🏷️ 分类", ["餐饮", "交通", "购物", "居住", "医疗", "教育", "工资", "其他"])
    note = st.text_input("📝 备注", placeholder="选填，比如：超市买菜")
    if st.form_submit_button("➕ 记一笔", use_container_width=True):
        db.table("records").insert({
            "date": str(rdate), "who": who, "type": rtype,
            "amount": amount, "category": category, "note": note
        }).execute()
        st.success("记录成功！")
        st.experimental_rerun()

# ===== 计算余额 =====
@st.cache_data(ttl=2)
def load_records():
    r = db.table("records").select("*").order("date", desc=True).execute()
    return pd.DataFrame(r.data) if r.data else pd.DataFrame()

df = load_records()

if not df.empty:
    df["金额符号"] = df.apply(lambda x: x["amount"] if x["type"] == "收入" else -x["amount"], axis=1)
    balance = get_opening() + df["金额符号"].sum()
else:
    balance = get_opening()

# 余额大字显示
st.markdown("---")
if st.button("🔄 刷新数据", use_container_width=True):
    st.cache_data.clear()
    st.experimental_rerun()
col_a, col_b, col_c = st.columns(3)
col_a.metric("💰 当前余额", f"¥{balance:,.2f}")
if not df.empty:
    col_b.metric("📈 总收入", f"¥{df[df.type=='收入'].amount.sum():,.2f}")
    col_c.metric("📉 总支出", f"¥{df[df.type=='支出'].amount.sum():,.2f}")


# ===== 流水明细 =====
st.markdown("---")
st.subheader("📝 收支明细")
if not df.empty:
    st.dataframe(
        df[["date", "who", "type", "category", "amount", "note"]],
        column_config={
            "date": "日期", "who": "记录人", "type": "类型",
            "category": "分类", "amount": st.column_config.NumberColumn("金额", format="¥%.2f"),
            "note": "备注"
        },
        hide_index=True, use_container_width=True
    )
    # 支出分类图
    exp = df[df.type == "支出"].groupby("category")["amount"].sum()
    if not exp.empty:
        st.subheader("📊 支出分类")
        st.bar_chart(exp)
else:
    st.info("还没有记录，先记一笔吧～")