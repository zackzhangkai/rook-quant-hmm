# 系统架构设计文档

## 概述

Rook Quant HMM 采用四层架构：**数据层 → 算法层 → 策略回测层 → 前端表现层**，
各层职责清晰、数据单向流动。

---

## 架构分层

### 1. 数据层 (`data_loader.py`)

**职责**：行情获取 & 特征工程

- 通过 `yfinance` 下载 OHLCV 历史数据
- 清洗缺失值，统一 DatetimeIndex
- 生成 7 维特征矩阵：

| 特征 | 说明 |
|------|------|
| `log_return` | 对数收益率 |
| `hl_range` | 归一化高低振幅 |
| `volume_change` | 成交量变化率 |
| `rsi` | 14 日 RSI |
| `macd_hist` | MACD 柱状值 |
| `bb_width` | 布林带宽度 |
| `atr` | 14 日 ATR |

**输出**：`(raw_ohlcv: DataFrame, features: DataFrame)`

### 2. 算法层 (`backtester.py` — HMM 部分)

**职责**：无监督市场状态分类

- 使用 `hmmlearn.GaussianHMM` 在 7 维特征空间上训练
- 协方差类型 `full`，最大迭代 200 轮
- 训练完成后通过 Viterbi 算法预测每日隐状态
- **状态映射**：按各隐状态内平均对数收益排序
  - 最高均值 → Bull (0)
  - 最低均值 → Bear (1)
  - 其余    → Sideways (2)

**输出**：`(model: GaussianHMM, mapped_states: ndarray)`

### 3. 策略回测层 (`backtester.py` — 回测部分)

**职责**：信号生成 & 绩效评估

- 仓位规则：
  - Bull → 1.0（满仓）
  - Sideways → 0.5（半仓）
  - Bear → 0.0（空仓）
- 逐日计算策略收益 = 前一日仓位 × 当日对数收益
- 计算累计净值曲线并与 Buy & Hold 基准对比
- 指标输出：

| 指标 | 说明 |
|------|------|
| 年化收益 | 日均收益 × 252 |
| Alpha | 策略年化 − 基准年化 |
| Sharpe Ratio | 均值/标准差 × √252 |
| 最大回撤 | 净值峰值到谷底的最大跌幅 |
| 胜率 | 正收益天数占比 |
| 盈亏比 | 平均盈利 / 平均亏损 |

### 4. 前端表现层 (`app.py`)

**职责**：交互式可视化

- **Streamlit** 提供 Web 框架、侧栏参数控件、KPI 指标卡片
- **Plotly** 渲染三类图表：
  1. **K 线行情图**：Candlestick + 状态色带 (vrect) 叠加
  2. **净值对比曲线**：策略 vs Buy & Hold
  3. **状态分布饼图**：Bull / Bear / Sideways 占比

---

## 数据流向

```
yfinance API
    │
    ▼
data_loader.fetch_ohlcv()  ──→  raw OHLCV
    │
    ▼
data_loader.engineer_features()  ──→  7-dim features
    │
    ▼
backtester.train_hmm()  ──→  raw hidden states
    │
    ▼
backtester.map_states()  ──→  mapped states (Bull/Bear/Sideways)
    │
    ▼
backtester.backtest()  ──→  equity curves + daily returns
    │
    ▼
backtester.calc_metrics()  ──→  performance dict
    │
    ▼
app.py (Streamlit + Plotly)  ──→  用户浏览器
```
