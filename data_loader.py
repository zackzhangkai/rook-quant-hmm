"""
data_loader.py – 数据加载与特征工程
====================================
- 利用 yfinance 下载历史行情
- 提取 Log Returns、High-Low Range、Volume Change 等特征
- 返回清洗后的 DataFrame 供 HMM 模型消费
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf
import ta


# ── 公共接口 ─────────────────────────────────────────────
def fetch_ohlcv(
    ticker: str = "SPY",
    period: str = "5y",
    interval: str = "1d",
) -> pd.DataFrame:
    """从 Yahoo Finance 下载 OHLCV 数据并做基本清洗。"""
    df = yf.download(ticker, period=period, interval=interval, progress=False)
    if df.empty:
        raise ValueError(f"无法获取 {ticker} 的行情数据，请检查 ticker 或网络。")

    # yfinance >= 0.2.31 可能返回 MultiIndex columns
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df.dropna(inplace=True)
    df.index = pd.to_datetime(df.index)
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """在 OHLCV 基础上生成 HMM 所需的多维度特征矩阵。"""
    out = pd.DataFrame(index=df.index)

    # 1. Log Returns
    out["log_return"] = np.log(df["Close"] / df["Close"].shift(1))

    # 2. High-Low Range (归一化)
    out["hl_range"] = (df["High"] - df["Low"]) / df["Close"]

    # 3. Volume 变化率
    out["volume_change"] = df["Volume"].pct_change()

    # 4. 技术指标 ─ RSI(14)
    out["rsi"] = ta.momentum.RSIIndicator(df["Close"], window=14).rsi()

    # 5. 技术指标 ─ MACD histogram
    macd = ta.trend.MACD(df["Close"])
    out["macd_hist"] = macd.macd_diff()

    # 6. 技术指标 ─ Bollinger Band Width
    bb = ta.volatility.BollingerBands(df["Close"], window=20)
    out["bb_width"] = (bb.bollinger_hband() - bb.bollinger_lband()) / df["Close"]

    # 7. 技术指标 ─ ATR(14)
    out["atr"] = ta.volatility.AverageTrueRange(
        df["High"], df["Low"], df["Close"], window=14
    ).average_true_range()

    out.dropna(inplace=True)
    return out


def load(
    ticker: str = "SPY",
    period: str = "5y",
    interval: str = "1d",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """一站式接口: 返回 (原始 OHLCV, 特征矩阵)。"""
    raw = fetch_ohlcv(ticker, period, interval)
    features = engineer_features(raw)
    # 对齐索引
    raw = raw.loc[features.index]
    return raw, features
