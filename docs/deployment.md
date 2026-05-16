# 部署说明文档

## 1. 环境要求

- Python 3.10+
- pip 22+
- Git 2.30+
- 网络连接（下载行情数据 & 安装依赖）

## 2. 虚拟环境隔离配置

本项目强制要求使用 **venv** 隔离依赖，避免全局环境污染。

```bash
# 创建虚拟环境
python3 -m venv .venv

# 激活 (macOS / Linux)
source .venv/bin/activate

# 激活 (Windows)
.venv\Scripts\activate

# 确认 Python 路径指向 .venv
which python   # 应输出 .../rook-quant-hmm/.venv/bin/python
```

## 3. 依赖锁定

安装并锁定依赖：

```bash
# 安装
pip install -r requirements.txt

# 生成精确锁定文件（可选，用于生产环境）
pip freeze > requirements.lock
```

`requirements.txt` 包含：

| 包 | 用途 |
|----|------|
| hmmlearn | HMM 模型 |
| ta | 技术分析指标 |
| yfinance | Yahoo Finance 数据 |
| streamlit | Web 界面 |
| plotly | 图表渲染 |

## 4. 本地运行

```bash
# 确保虚拟环境已激活
streamlit run app.py --server.port 8501

# 浏览器访问
# http://localhost:8501
```

## 5. Git 自动化推送到 GitHub

### 5.1 初始化本地仓库

```bash
cd /tmp/rook-quant-hmm
git init
git add .
git commit -m "feat: initial commit – HMM quant system"
```

### 5.2 创建远程仓库 (GitHub CLI)

```bash
# 使用 gh CLI 创建（需要提前 gh auth login）
gh repo create rook-quant-hmm --public --source=. --remote=origin --push

# 或者手动关联已有仓库：
# git remote add origin https://github.com/<USER>/rook-quant-hmm.git
# git branch -M main
# git push -u origin main
```

### 5.3 后续更新

```bash
git add .
git commit -m "feat: ..."
git push origin main
```

## 6. 生产部署建议

| 方式 | 说明 |
|------|------|
| **Streamlit Cloud** | 绑定 GitHub 仓库即可一键部署 |
| **Docker** | 编写 Dockerfile，`streamlit run app.py` 作为 CMD |
| **云服务器** | 使用 systemd 或 supervisor 管理进程 |

## 7. .gitignore 要点

```
.venv/
__pycache__/
*.pyc
*.log
.DS_Store
```

确保 `.venv` 目录不被提交到远程仓库。
