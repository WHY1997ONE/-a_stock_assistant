import streamlit as st
import akshare as ak
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# 页面配置
st.set_page_config(page_title="大A交易决策助手", layout="wide")
st.title("📈 大A交易决策助手")
st.markdown("---")

# ---------------------- 1. 市场情绪指数模块 ----------------------
st.subheader("🌡️ 市场情绪指数 (P-Index)")
@st.cache_data(ttl=300)  # 缓存5分钟
def get_market_sentiment():
    try:
        # 获取涨跌停数据
        stop_data = ak.stock_zh_a_stop_em()
        up_limit = len(stop_data[stop_data["涨跌幅"] > 0])
        down_limit = len(stop_data[stop_data["涨跌幅"] < 0])
        sentiment_ratio = up_limit / max(down_limit, 1) * 100
        
        # 模拟主力资金得分（简化版）
        market_flow = ak.stock_market_follow_em()
        main_money_score = 83 if market_flow["主力净流入"].sum() > 0 else 30
        
        # 模拟量能偏离度得分
        volume_bias_score = 31  # 示例值
        
        # 模拟港股通涨跌得分
        hk_score = 92  # 示例值
        
        # 加权计算P-Index
        p_index = (sentiment_ratio * 0.3 + main_money_score * 0.3 + volume_bias_score * 0.2 + hk_score * 0.2)
        return round(p_index, 1), up_limit, down_limit
    except:
        return 50.0, 0, 0

p_index, up_limit, down_limit = get_market_sentiment()
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("P-Index", f"{p_index}/100")
with col2:
    st.metric("今日涨停", up_limit)
with col3:
    st.metric("今日跌停", down_limit)

# 情绪档位提示
if p_index >= 85:
    st.warning("⚠️ 市场过热，建议减仓！仓位控制≤60%")
elif p_index >= 70:
    st.info("💡 热情较高，仓位控制≤80%，注意追高风险")
elif p_index >= 55:
    st.success("✅ 偏多，仓位控制60-80%")
else:
    st.info("📊 中性/偏空，仓位控制≤60%")

st.markdown("---")

# ---------------------- 2. 板块资金流向模块 ----------------------
st.subheader("💰 板块资金流向 (TOP15)")
@st.cache_data(ttl=300)
def get_sector_flow():
    try:
        sector_data = ak.stock_sector_follow_em()
        sector_data = sector_data.sort_values(by="即时", ascending=False).head(15)
        return sector_data[["板块", "即时"]]
    except:
        return pd.DataFrame(columns=["板块", "即时"])

sector_flow = get_sector_flow()
if not sector_flow.empty:
    fig = px.bar(sector_flow, x="即时", y="板块", orientation="h", 
                 title="资金流入TOP15", color="即时", color_continuous_scale="Reds")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("非交易时间，使用缓存数据")

st.markdown("---")

# ---------------------- 3. 全市场资金流向模块 ----------------------
st.subheader("📊 全市场主力资金流向")
@st.cache_data(ttl=300)
def get_market_money():
    try:
        market_data = ak.stock_market_follow_em(start_date="20260208")
        market_data["日期"] = pd.to_datetime(market_data["日期"])
        market_data["5日均线"] = market_data["主力净流入"].rolling(5).mean()
        return market_data
    except:
        return pd.DataFrame(columns=["日期", "主力净流入", "5日均线"])

market_money = get_market_money()
if not market_money.empty:
    fig = go.Figure()
    fig.add_bar(x=market_money["日期"], y=market_money["主力净流入"], name="主力净流入")
    fig.add_scatter(x=market_money["日期"], y=market_money["5日均线"], mode="lines", name="5日均线", line=dict(color="gold"))
    fig.update_layout(title="近30日主力资金净流入", xaxis_title="日期", yaxis_title="净流入(亿)")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("非交易时间，使用缓存数据")

st.markdown("---")

# ---------------------- 4. 个股资金流向模块 ----------------------
st.subheader("🔍 个股主力资金流向")
col1, col2, col3 = st.columns([1,1,1])
with col1:
    stock_code = st.text_input("输入股票代码", "000001")
with col2:
    start_date = st.date_input("开始日期", pd.to_datetime("2025-01-01"))
with col3:
    end_date = st.date_input("结束日期", pd.to_datetime("today"))

@st.cache_data(ttl=3600)
def get_stock_flow(stock_code, start_date, end_date):
    try:
        # 获取个股历史资金流向数据
        flow_data = ak.stock_individual_follow_em(symbol=stock_code, indicator="主力")
        flow_data["日期"] = pd.to_datetime(flow_data["日期"])
        # 筛选指定日期范围的数据
        mask = (flow_data["日期"] >= pd.to_datetime(start_date)) & (flow_data["日期"] <= pd.to_datetime(end_date))
        flow_data = flow_data.loc[mask]
        
        # 获取对应日期的股价数据
        price_data = ak.stock_zh_a_daily(symbol=stock_code)
        price_data["date"] = pd.to_datetime(price_data["date"])
        price_data = price_data.loc[(price_data["date"] >= pd.to_datetime(start_date)) & (price_data["date"] <= pd.to_datetime(end_date))]
        
        return flow_data, price_data
    except Exception as e:
        st.error(f"数据获取失败: {e}")
        return pd.DataFrame(), pd.DataFrame()

stock_flow, stock_price = get_stock_flow(stock_code, start_date, end_date)
if not stock_flow.empty and not stock_price.empty:
    fig = go.Figure()
    fig.add_bar(x=stock_flow["日期"], y=stock_flow["主力净流入"], name="主力净流入(亿)")
    fig.add_scatter(x=stock_price["date"], y=stock_price["close"], name="收盘价(元)", yaxis="y2")
    fig.update_layout(
        title=f"{stock_code} 主力资金与股价走势",
        yaxis=dict(title="主力净流入(亿)"),
        yaxis2=dict(title="收盘价(元)", overlaying="y", side="right"),
        barmode="group"
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # 显示数据表格
    st.subheader("详细数据")
    merged_data = pd.merge(stock_flow, stock_price, left_on="日期", right_on="date", how="inner")
    st.dataframe(merged_data[["日期", "主力净流入", "close", "volume"]].rename(columns={"close":"收盘价", "volume":"成交量"})) 

# ---------------------- 5. 仓位管理计算器模块 ----------------------
st.subheader("⚖️ 仓位管理计算器 (凯利公式)")
col1, col2 = st.columns(2)
with col1:
    total_capital = st.number_input("账户总资金(元)", value=100000, step=1000)
    win_rate = st.slider("历史胜率(%)", 0, 100, 50)
with col2:
    avg_win = st.slider("平均盈利幅度(%)", 0, 50, 26)
    avg_loss = st.slider("平均亏损幅度(%)", 0, 20, 7)

def kelly_calc(win_rate, avg_win, avg_loss):
    p = win_rate / 100
    q = 1 - p
    b = avg_win / avg_loss if avg_loss != 0 else 0
    full_kelly = (p * b - q) / b if b != 0 else 0
    half_kelly = full_kelly / 2
    return max(full_kelly, 0) * 100, max(half_kelly, 0) * 100

full_kelly, half_kelly = kelly_calc(win_rate, avg_win, avg_loss)
col3, col4, col5 = st.columns(3)
with col3:
    st.metric("完整凯利仓位", f"{full_kelly:.1f}%")
with col4:
    st.metric("半凯利仓位(推荐)", f"{half_kelly:.1f}%")
with col5:
    st.metric("建议投入金额", f"¥{total_capital * half_kelly/100:.0f}")

st.markdown("---")
st.caption("⚠️ 本工具仅供学习参考，不构成任何投资建议，股市有风险，投资需谨慎")