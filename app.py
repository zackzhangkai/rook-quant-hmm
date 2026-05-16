"""
app.py – Streamlit Web 交互入口
================================
- Plotly K 线行情图 + HMM 状态色带叠加
- 策略净值 vs 基准对比曲线
- 绩效指标 KPI 仪表盘
"""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

import data_loader
import backtester

# ── 页面配置 ──────────────────────────────────────────────
st.set_page_config(
    page_title="Rook Quant HMM",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Rook Quant HMM – AI 市场状态识别量化系统")
st.markdown("基于隐马尔可夫模型 (HMM) 的市场状态自动分类与量化回测平台")

# ── 侧栏参数 ─────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ 参数设置")
    ticker = st.text_input("Ticker (股票代码)", value="SPY")
    period = st.selectbox("历史周期", ["1y", "2y", "3y", "5y", "10y"], index=3)
    n_states = st.slider("HMM 隐状态数", 2, 5, 3)
    run_btn = st.button("🚀 运行分析", type="primary", use_container_width=True)

# ── 主流程 ────────────────────────────────────────────────
if run_btn:
    with st.spinner("正在下载数据 & 训练 HMM ..."):
        try:
            raw, features = data_loader.load(ticker, period)
        except Exception as e:
            st.error(f"数据加载失败: {e}")
            st.stop()

        model, raw_states = backtester.train_hmm(features, n_states=n_states)
        mapped = backtester.map_states(raw_states, features["log_return"])
        bt = backtester.backtest(raw, features, mapped)
        metrics = backtester.calc_metrics(bt)

    # ── KPI 指标 ──────────────────────────────────────────
    st.subheader("📊 绩效指标")
    cols = st.columns(4)
    metric_items = list(metrics.items())
    for i, (k, v) in enumerate(metric_items[:4]):
        cols[i].metric(label=k, value=v)
    cols2 = st.columns(4)
    for i, (k, v) in enumerate(metric_items[4:]):
        cols2[i].metric(label=k, value=v)

    # ── K 线 + 状态色带 ──────────────────────────────────
    st.subheader("🕯️ K 线行情 & HMM 状态色带")

    ohlc = raw.loc[bt.index]

    fig1 = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.7, 0.3],
        subplot_titles=("K 线 & 状态色带", "成交量"),
    )

    # 蜡烛图
    fig1.add_trace(
        go.Candlestick(
            x=ohlc.index,
            open=ohlc["Open"],
            high=ohlc["High"],
            low=ohlc["Low"],
            close=ohlc["Close"],
            name="K线",
        ),
        row=1, col=1,
    )

    # 状态色带 (用 vrect 渲染连续同状态区间)
    prev_state = bt["state"].iloc[0]
    start = bt.index[0]
    for i in range(1, len(bt)):
        cur = bt["state"].iloc[i]
        if cur != prev_state or i == len(bt) - 1:
            end = bt.index[i]
            fig1.add_vrect(
                x0=start, x1=end,
                fillcolor=backtester.STATE_COLORS.get(prev_state, "#888"),
                opacity=0.12,
                layer="below",
                line_width=0,
                row=1, col=1,
            )
            start = end
            prev_state = cur

    # 成交量
    fig1.add_trace(
        go.Bar(x=ohlc.index, y=ohlc["Volume"], name="成交量", marker_color="#78909c"),
        row=2, col=1,
    )

    fig1.update_layout(
        height=650,
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        legend=dict(orientation="h", y=1.02),
    )
    st.plotly_chart(fig1, use_container_width=True)

    # ── 净值对比曲线 ─────────────────────────────────────
    st.subheader("💰 策略净值 vs 基准")

    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=bt.index, y=bt["strategy_equity"],
        mode="lines", name="HMM 策略",
        line=dict(color="#26a69a", width=2),
    ))
    fig2.add_trace(go.Scatter(
        x=bt.index, y=bt["benchmark_equity"],
        mode="lines", name="基准 (Buy & Hold)",
        line=dict(color="#ef5350", width=2, dash="dash"),
    ))
    fig2.update_layout(
        height=400,
        template="plotly_dark",
        yaxis_title="累计净值",
        legend=dict(orientation="h", y=1.05),
    )
    st.plotly_chart(fig2, use_container_width=True)

    # ── 状态分布 ──────────────────────────────────────────
    st.subheader("🔬 市场状态分布")
    state_counts = pd.Series(mapped).map(backtester.STATE_LABELS).value_counts()
    fig3 = go.Figure(go.Pie(
        labels=state_counts.index,
        values=state_counts.values,
        marker=dict(colors=["#26a69a", "#ef5350", "#ffa726"]),
        hole=0.4,
    ))
    fig3.update_layout(height=350, template="plotly_dark")
    st.plotly_chart(fig3, use_container_width=True)

    st.success("✅ 分析完成！")

else:
    st.info("👈 请在左侧设置参数后点击「运行分析」")
