# Rook Quant HMM

> 基于隐马尔可夫模型 (HMM) 的 AI 市场状态识别量化交易系统

## 📋 项目简介

本系统利用 **GaussianHMM** 对多维度技术指标进行无监督聚类，自动将市场划分为
**牛市 (Bull)**、**熊市 (Bear)** 和 **震荡 (Sideways)** 三种状态，
并根据状态生成仓位信号进行回测，最终通过 **Streamlit + Plotly** 提供交互式可视化界面。

## 🗂️ 目录结构

```
rook-quant-hmm/
├── app.py                  # Streamlit Web 入口
├── data_loader.py          # 数据加载 & 特征工程
├── backtester.py           # HMM 训练 & 回测引擎
├── requirements.txt        # Python 依赖
├── .gitignore
├── README.md               # 本文件
└── docs/
    ├── architecture.md     # 系统架构设计
    └── deployment.md       # 部署说明
```

## ⚡ 快速启动 (基于 venv)

```bash
# 1. 克隆仓库
git clone https://github.com/<YOUR_USER>/rook-quant-hmm.git
cd rook-quant-hmm

# 2. 创建 & 激活虚拟环境
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动 Streamlit
streamlit run app.py
```

浏览器自动打开 `http://localhost:8501`，在左侧栏设置参数后点击 **🚀 运行分析** 即可。

## 🔧 技术栈

| 组件 | 用途 |
|------|------|
| **hmmlearn** | GaussianHMM 无监督状态分类 |
| **ta** | 技术分析指标 (RSI, MACD, BB, ATR) |
| **yfinance** | Yahoo Finance 行情数据下载 |
| **Streamlit** | Web 交互界面 |
| **Plotly** | K 线、净值曲线、状态色带等可视化 |

## 📄 License

MIT
