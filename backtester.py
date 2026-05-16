"""
backtester.py – HMM 市场状态分类 & 回测引擎
=============================================
- 训练 GaussianHMM 进行无监督市场状态分类
- 自动将隐状态映射为 牛市 / 熊市 / 震荡
- 生成持仓信号并计算 Alpha、最大回撤、胜率等指标
"""

from __future__ import annotations

import warnings
import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM

warnings.filterwarnings("ignore", category=DeprecationWarning)

# ── 状态标签 ──────────────────────────────────────────────
STATE_LABELS = {0: "Bull 🟢", 1: "Bear 🔴", 2: "Sideways 🟡"}
STATE_COLORS = {0: "#26a69a", 1: "#ef5350", 2: "#ffa726"}


# ── HMM 训练 ─────────────────────────────────────────────
def train_hmm(
    features: pd.DataFrame,
    n_states: int = 3,
    n_iter: int = 200,
    random_state: int = 42,
) -> tuple[GaussianHMM, np.ndarray]:
    """训练 GaussianHMM 并返回 (模型, 状态序列)。"""
    X = features.values
    model = GaussianHMM(
        n_components=n_states,
        covariance_type="full",
        n_iter=n_iter,
        random_state=random_state,
        verbose=False,
    )
    model.fit(X)
    states = model.predict(X)
    return model, states


def map_states(
    states: np.ndarray,
    returns: pd.Series,
) -> np.ndarray:
    """
    根据各隐状态内的平均收益自动映射:
        最高均值 → Bull(0)
        最低均值 → Bear(1)
        中间    → Sideways(2)
    """
    unique = np.unique(states)
    mean_ret = {s: returns.iloc[states == s].mean() for s in unique}
    sorted_states = sorted(mean_ret, key=mean_ret.get, reverse=True)  # type: ignore

    mapping: dict[int, int] = {}
    if len(sorted_states) >= 3:
        mapping[sorted_states[0]] = 0  # Bull
        mapping[sorted_states[-1]] = 1  # Bear
        for s in sorted_states[1:-1]:
            mapping[s] = 2  # Sideways
    elif len(sorted_states) == 2:
        mapping[sorted_states[0]] = 0
        mapping[sorted_states[1]] = 1
    else:
        mapping[sorted_states[0]] = 2

    return np.array([mapping[s] for s in states])


# ── 信号 & 持仓 ──────────────────────────────────────────
def generate_positions(mapped_states: np.ndarray) -> np.ndarray:
    """
    根据市场状态生成仓位:
        Bull     → 满仓 (1.0)
        Sideways → 半仓 (0.5)
        Bear     → 空仓 (0.0)
    """
    pos = np.where(mapped_states == 0, 1.0, np.where(mapped_states == 2, 0.5, 0.0))
    return pos


# ── 回测引擎 ─────────────────────────────────────────────
def backtest(
    raw: pd.DataFrame,
    features: pd.DataFrame,
    mapped_states: np.ndarray,
) -> pd.DataFrame:
    """逐日回测, 返回含净值、基准、持仓等列的 DataFrame。"""
    bt = pd.DataFrame(index=features.index)
    bt["close"] = raw.loc[features.index, "Close"].values
    bt["log_return"] = np.log(bt["close"] / bt["close"].shift(1))
    bt["state"] = mapped_states
    bt["position"] = generate_positions(mapped_states)

    # 策略日收益 = 仓位(前一日决策) × 当日对数收益
    bt["strategy_return"] = bt["position"].shift(1) * bt["log_return"]
    bt.dropna(inplace=True)

    # 累计净值
    bt["strategy_equity"] = np.exp(bt["strategy_return"].cumsum())
    bt["benchmark_equity"] = np.exp(bt["log_return"].cumsum())
    return bt


# ── 绩效指标 ─────────────────────────────────────────────
def calc_metrics(bt: pd.DataFrame) -> dict:
    """计算核心回测绩效指标。"""
    strat = bt["strategy_return"]
    bench = bt["log_return"]
    trading_days = 252

    # 年化收益
    ann_strat = strat.mean() * trading_days
    ann_bench = bench.mean() * trading_days

    # Alpha
    alpha = ann_strat - ann_bench

    # Sharpe
    sharpe = (strat.mean() / strat.std()) * np.sqrt(trading_days) if strat.std() > 0 else 0.0

    # 最大回撤
    cum = bt["strategy_equity"]
    peak = cum.cummax()
    dd = (cum - peak) / peak
    max_dd = dd.min()

    # 胜率
    win_rate = (strat > 0).sum() / len(strat) if len(strat) > 0 else 0.0

    # 盈亏比
    wins = strat[strat > 0]
    losses = strat[strat < 0]
    profit_loss = abs(wins.mean() / losses.mean()) if len(losses) > 0 and losses.mean() != 0 else float("inf")

    return {
        "年化收益 (策略)": f"{ann_strat:.2%}",
        "年化收益 (基准)": f"{ann_bench:.2%}",
        "Alpha": f"{alpha:.2%}",
        "Sharpe Ratio": f"{sharpe:.2f}",
        "最大回撤": f"{max_dd:.2%}",
        "胜率": f"{win_rate:.2%}",
        "盈亏比": f"{profit_loss:.2f}",
        "交易天数": len(bt),
    }
