<p align="center">
  <img src="https://img.shields.io/badge/version-v1.0.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/python-3.9+-green.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-orange.svg" alt="License">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen.svg" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/tests-45%20passed-success.svg" alt="Tests">
</p>

<h1 align="center">🌐 LLMGateway</h1>

<p align="center">
  <b>轻量级多后端 LLM 统一 API 网关</b><br>
  <i>Lightweight Multi-Backend LLM Unified API Gateway</i>
</p>

<p align="center">
  <a href="#简体中文">简体中文</a> ·
  <a href="#繁體中文">繁體中文</a> ·
  <a href="#english">English</a>
</p>

---

<a id="简体中文"></a>

## 🎉 项目介绍

**LLMGateway** 是一款面向开发者和团队的 **轻量级多后端 LLM 统一 API 网关**，旨在解决大语言模型（LLM）接入过程中的碎片化问题。

### 🔍 解决的痛点

在日常开发中，接入多个 LLM 服务商往往意味着：

- 📌 每个服务商的 API 格式各不相同，需要编写大量适配代码
- 📌 切换模型或服务商时，下游应用需要大规模重构
- 📌 缺乏统一的负载均衡、故障转移和限流机制
- 📌 Token 用量难以追踪，成本控制困难
- 📌 现有网关方案过于笨重，依赖堆叠，部署复杂

### 🌟 核心价值

LLMGateway 以 **"一个入口，统一管理"** 为核心理念，通过 OpenAI 兼容的 API 格式，将 OpenAI、DeepSeek、Claude、Gemini、Ollama 五大主流 LLM 后端整合到单一网关之下。开发者只需对接一个 API 端点，即可灵活调度所有模型资源。

### 💡 差异化亮点

- 🪶 **零外部依赖** —— 核心功能完全基于 Python 标准库实现，无需安装任何第三方包
- ⚡ **开箱即用** —— 复制配置文件、启动服务，两步完成部署
- 🎨 **内置深色主题仪表盘** —— 实时监控请求状态、后端健康度、Token 用量
- 🔧 **YAML 配置驱动** —— 所有行为均可通过配置文件灵活调整，无需改代码
- 🛡️ **生产级可靠性** —— 自动故障转移、滑动窗口限流、健康检查，一个不少

### 🧭 灵感来源

灵感来源于日常使用多个 LLM API 时的切肤之痛：每接入一个新模型就要改一堆代码，服务商宕机时没有自动降级方案，Token 费用如流水却无从追踪。LLMGateway 诞生于这些真实场景，力求以最简洁的方式解决最普遍的问题。

---

## ✨ 核心特性

| 特性 | 说明 |
|------|------|
| 🤖 **5 种 LLM 后端支持** | 全面适配 OpenAI、DeepSeek、Claude、Gemini、Ollama |
| 🔗 **OpenAI API 兼容** | 完整支持 `/v1/chat/completions` 和 `/v1/models` 端点，**无缝对接现有应用** |
| ⚖️ **三种负载均衡策略** | 支持 **轮询（Round-Robin）**、**随机（Random）**、**加权（Weighted）** 三种策略 |
| 🔄 **故障自动转移** | 后端异常时自动切换至健康节点，**保障服务不中断** |
| 🔁 **智能重试机制** | 可配置的请求重试次数与超时时间，提升请求成功率 |
| 📡 **流式 SSE 响应** | 完整支持 Server-Sent Events 流式输出，**实时返回生成内容** |
| 🚦 **滑动窗口速率限制** | 按 IP 和 API Key 双维度限流，支持 **每分钟 / 每小时** 两级阈值 |
| 📊 **Token 用量统计** | 实时追踪 Prompt / Completion Token 消耗，**精准掌控成本** |
| 📈 **内置 Web 监控仪表盘** | 深色主题 UI，实时展示请求统计、后端状态、模型用量 |
| 📝 **YAML 配置驱动** | 所有参数通过 `config.yaml` 管理，**零代码修改即可调整行为** |
| 🧪 **45 个单元/集成测试** | 完善的测试覆盖，保障代码质量与功能稳定性 |
| 🪶 **零外部依赖** | 核心功能仅依赖 Python 标准库，**部署极其轻量** |

---

## 🚀 快速开始

### 📋 环境要求

- **Python** 3.9 或更高版本
- **操作系统**：Linux / macOS / Windows
- **网络**：能访问所配置的 LLM 后端 API 地址

### 📥 安装步骤

```bash
# 1. 克隆仓库
git clone https://github.com/gitstq/LLMGateway.git
cd LLMGateway

# 2. 复制并编辑配置文件
cp config.example.yaml config.yaml
# 使用你喜欢的编辑器修改 config.yaml，填入真实的 API Key 和后端地址

# 3. 启动网关（默认读取 config.yaml）
python -m llmgateway

# 或者指定自定义配置文件路径
python -m llmgateway --config /path/to/my.yaml

# 查看版本信息
python -m llmgateway --version
```

### 🎯 启动成功

启动后你会看到类似以下日志输出：

```
INFO:llmgateway:LLMGateway v1.0.0 starting...
INFO:llmgateway:Configuration loaded from config.yaml
INFO:llmgateway:Registered backend: openai-gpt4 (type=openai, models=['gpt-4', 'gpt-4o'])
INFO:llmgateway:Registered backend: deepseek (type=openai, models=['deepseek-chat'])
INFO:llmgateway:Gateway server listening on 0.0.0.0:9090
INFO:llmgateway:Dashboard server running on http://0.0.0.0:9091
```

此时：
- 🌐 API 网关运行在 **`http://localhost:9090`**
- 📊 监控仪表盘运行在 **`http://localhost:9091`**

---

## 📖 详细使用指南

### 🔧 配置文件详解

配置文件 `config.yaml` 是 LLMGateway 的核心，以下是完整的配置项说明：

#### 服务器配置

```yaml
server:
  host: "0.0.0.0"        # 监听地址，0.0.0.0 表示所有网卡
  port: 9090              # API 网关端口
  dashboard_port: 9091    # 监控仪表盘端口
  log_level: "INFO"       # 日志级别：DEBUG / INFO / WARNING / ERROR
```

#### 后端配置

每个后端支持以下参数：

| 参数 | 必填 | 说明 |
|------|------|------|
| `name` | ✅ | 后端名称，用于标识和日志输出 |
| `type` | ✅ | 后端类型：`openai` / `claude` / `gemini` / `ollama` |
| `base_url` | 部分 | API 基础地址（`openai` 和 `ollama` 类型需要） |
| `api_key` | 部分 | API 密钥（`ollama` 本地部署可不填） |
| `models` | ✅ | 该后端支持的模型列表 |
| `weight` | ❌ | 负载均衡权重，默认为 1，数值越大流量越多 |
| `timeout` | ❌ | 请求超时时间（秒），默认 60 |
| `max_retries` | ❌ | 最大重试次数，默认 2 |

```yaml
backends:
  - name: "openai-gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4", "gpt-4o", "gpt-3.5-turbo"]
    weight: 5
    timeout: 60
    max_retries: 2

  - name: "deepseek"
    type: "openai"           # DeepSeek 兼容 OpenAI 格式
    base_url: "https://api.deepseek.com"
    api_key: "sk-xxx"
    models: ["deepseek-chat", "deepseek-coder"]
    weight: 3

  - name: "claude"
    type: "claude"
    api_key: "sk-ant-xxx"
    models: ["claude-3-opus", "claude-3-sonnet"]
    weight: 3

  - name: "gemini"
    type: "gemini"
    api_key: "AIzaXXX"
    models: ["gemini-pro", "gemini-1.5-pro"]
    weight: 2

  - name: "ollama-local"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3", "codellama", "mistral"]
    weight: 1
    timeout: 120
```

#### 路由与负载均衡

```yaml
routing:
  strategy: "weighted"            # 策略：round-robin / random / weighted
  fallback: true                  # 故障时自动切换到其他后端
  health_check_interval: 30       # 健康检查间隔（秒）
```

**策略说明：**

- **`round-robin`** —— 按顺序轮流分配请求，适合后端性能相近的场景
- **`random`** —— 随机选择后端，适合简单场景
- **`weighted`** —— 按权重随机分配，权重越高被选中概率越大，适合异构后端

#### 速率限制

```yaml
rate_limit:
  enabled: true                  # 是否启用限流
  requests_per_minute: 60        # 每个 IP/API Key 每分钟最大请求数
  requests_per_hour: 1000        # 每个 IP/API Key 每小时最大请求数
```

#### 统计配置

```yaml
stats:
  enabled: true                  # 是否启用统计
  retention_hours: 24            # 请求记录保留时长（小时）
```

### 📡 API 使用示例

#### 聊天补全（非流式）

```bash
curl http://localhost:9090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "system", "content": "你是一个有帮助的助手。"},
      {"role": "user", "content": "请用一句话介绍量子计算。"}
    ],
    "temperature": 0.7,
    "max_tokens": 500
  }'
```

#### 聊天补全（流式）

```bash
curl http://localhost:9090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

#### 查看可用模型

```bash
curl http://localhost:9090/v1/models
```

#### 健康检查

```bash
curl http://localhost:9090/health
```

### 🔑 使用 API Key 认证

通过 HTTP Header 传递 API Key 进行身份识别（用于限流统计）：

```bash
# 方式一：Authorization Bearer Token
curl http://localhost:9090/v1/chat/completions \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hi"}]}'

# 方式二：X-API-Key Header
curl http://localhost:9090/v1/chat/completions \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hi"}]}'
```

### 📊 访问监控仪表盘

在浏览器中打开 **`http://localhost:9091`**，即可查看：

- 📈 总请求数、成功率、平均延迟、Token 用量
- ⚡ 各后端健康状态与请求统计
- 🤖 模型使用排行（按 Token 消耗排序）
- 📋 最近请求日志（含状态码、延迟、错误信息）

仪表盘每 **3 秒** 自动刷新数据。

### 🎯 典型使用场景

**场景一：多模型 A/B 测试**

为不同模型配置相同权重，观察实际效果：

```yaml
backends:
  - name: "gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4"]
    weight: 1

  - name: "claude"
    type: "claude"
    api_key: "sk-ant-xxx"
    models: ["claude-3-opus"]
    weight: 1

routing:
  strategy: "weighted"
```

**场景二：本地 + 云端混合部署**

将 Ollama 本地模型作为主用，云端 API 作为备用：

```yaml
backends:
  - name: "local-llama"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3"]
    weight: 10              # 高权重，优先使用本地

  - name: "cloud-gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4"]
    weight: 1               # 低权重，作为备用

routing:
  strategy: "weighted"
  fallback: true            # 本地不可用时自动切换云端
```

---

## 💡 设计思路与迭代规划

### 🏗️ 设计理念

LLMGateway 的设计遵循以下核心原则：

1. **简洁至上** —— 用最少的代码实现最完整的功能，拒绝过度工程
2. **零依赖哲学** —— 核心功能基于 Python 标准库，降低部署门槛和供应链风险
3. **配置即行为** —— 一切可配置，无需改代码即可调整运行策略
4. **渐进式复杂度** —— 默认配置即可运行，高级功能按需开启

### 🔧 技术选型原因

| 决策 | 原因 |
|------|------|
| Python 标准库 `http.server` | 零依赖，满足中小规模网关需求，部署简单 |
| YAML 配置格式 | 人类可读性强，嵌套结构清晰，社区广泛使用 |
| 内置 YAML 解析器 | 避免强制依赖 PyYAML，同时保留可选的 PyYAML 支持 |
| 线程模型 | 简单可靠，适合 I/O 密集型的代理转发场景 |
| SSE 流式转发 | 与 OpenAI API 行为完全一致，下游无感知 |

### 🗺️ 后续迭代计划

- [ ] 🔐 **API Key 管理与鉴权** —— 内置 Key 生成、配额管理、权限控制
- [ ] 📊 **Prometheus 指标导出** —— 对接 Grafana 等监控体系
- [ ] 🔄 **请求缓存** —— 相同请求智能缓存，降低 API 调用成本
- [ ] 📝 **请求/响应日志持久化** —— 支持写入文件或数据库
- [ ] 🐳 **Docker 镜像发布** —— 一键容器化部署
- [ ] 🌐 **多用户支持** —— 用户注册、用量配额、独立统计
- [ ] 🔌 **插件系统** —— 支持自定义中间件（如内容过滤、日志审计）
- [ ] 📡 **WebSocket 支持** —— 实时双向通信场景

---

## 📦 打包与部署指南

### 🐍 使用 pip 安装

```bash
cd LLMGateway
pip install .

# 安装后可直接使用命令行工具
llmgateway --config config.yaml
```

### 🐳 Docker 部署（推荐）

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
EXPOSE 9090 9091
CMD ["python", "-m", "llmgateway", "--config", "config.yaml"]
```

```bash
# 构建镜像
docker build -t llmgateway .

# 运行容器
docker run -d \
  -p 9090:9090 \
  -p 9091:9091 \
  -v $(pwd)/config.yaml:/app/config.yaml \
  --name llmgateway \
  llmgateway
```

### 🖥️ systemd 服务部署（Linux）

创建 `/etc/systemd/system/llmgateway.service`：

```ini
[Unit]
Description=LLMGateway API Gateway
After=network.target

[Service]
Type=simple
User=llmgateway
WorkingDirectory=/opt/llmgateway
ExecStart=/usr/bin/python3 -m llmgateway --config config.yaml
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable llmgateway
sudo systemctl start llmgateway
sudo systemctl status llmgateway
```

### 🔄 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name gateway.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:9090;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # SSE 流式支持
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }

    location /dashboard/ {
        proxy_pass http://127.0.0.1:9091/;
        proxy_set_header Host $host;
    }
}
```

### 🌐 兼容环境

| 环境 | 支持情况 |
|------|----------|
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支持 |
| macOS | ✅ 完全支持 |
| Windows | ✅ 完全支持 |
| Docker | ✅ 推荐 |
| Raspberry Pi | ✅ 支持（配合 Ollama 本地模型） |

---

## 🤝 贡献指南

我们欢迎并感谢每一位贡献者！无论是提交 Bug 报告、改进文档，还是贡献代码，都是对项目的宝贵支持。

### 📋 提交 PR 流程

1. **Fork** 本仓库到你的 GitHub 账号
2. **Clone** 你的 Fork 到本地
3. 创建特性分支：`git checkout -b feature/your-feature-name`
4. 编写代码并确保通过所有测试：`python -m pytest tests/`
5. 提交变更：`git commit -m "feat: 描述你的改动"`
6. 推送到远程：`git push origin feature/your-feature-name`
7. 在 GitHub 上创建 **Pull Request**

### 📝 Commit 规范

请遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
feat: 新增功能
fix: 修复 Bug
docs: 文档更新
style: 代码格式调整
refactor: 代码重构
test: 测试相关
chore: 构建/工具链相关
```

### 🐛 提交 Issue

提交 Issue 时，请尽量包含以下信息：

- **问题描述** —— 清晰描述遇到的问题
- **复现步骤** —— 如何复现该问题
- **期望行为** —— 你期望的正确行为是什么
- **环境信息** —— 操作系统、Python 版本、配置文件（脱敏后）
- **日志输出** —— 相关的错误日志

---

## 📄 开源协议

本项目基于 **[MIT License](https://opensource.org/licenses/MIT)** 开源。

```
MIT License

Copyright (c) 2024 LLMGateway

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

**简单来说**：你可以自由使用、修改、分发本项目，包括用于商业用途，唯一的要求是保留版权声明和许可声明。

---

<p align="center">
  如果你觉得 LLMGateway 对你有帮助，欢迎给一个 ⭐ Star！<br>
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---
---

<a id="繁體中文"></a>

## 🎉 專案介紹

**LLMGateway** 是一款面向開發者與團隊的 **輕量級多後端 LLM 統一 API 閘道器**，旨在解決大型語言模型（LLM）接入過程中的碎片化問題。

### 🔍 解決的痛點

在日常開發中，接入多個 LLM 服務商往往意味著：

- 📌 每個服務商的 API 格式各不相同，需要編寫大量適配程式碼
- 📌 切換模型或服務商時，下游應用需要大規模重構
- 📌 缺乏統一的負載平衡、故障轉移與限流機制
- 📌 Token 用量難以追蹤，成本控制困難
- 📌 現有閘道器方案過於笨重，依賴堆疊，部署複雜

### 🌟 核心價值

LLMGateway 以 **「一個入口，統一管理」** 為核心理念，透過 OpenAI 相容的 API 格式，將 OpenAI、DeepSeek、Claude、Gemini、Ollama 五大主流 LLM 後端整合到單一閘道器之下。開發者只需對接一個 API 端點，即可靈活調度所有模型資源。

### 💡 差異化亮點

- 🪶 **零外部依賴** —— 核心功能完全基於 Python 標準函式庫實現，無需安裝任何第三方套件
- ⚡ **開箱即用** —— 複製設定檔、啟動服務，兩步完成部署
- 🎨 **內建深色主題儀表板** —— 即時監控請求狀態、後端健康度、Token 用量
- 🔧 **YAML 設定驅動** —— 所有行為均可透過設定檔靈活調整，無需改程式碼
- 🛡️ **生產級可靠性** —— 自動故障轉移、滑動視窗限流、健康檢查，一個不少

### 🧭 靈感來源

靈感來自於日常使用多個 LLM API 時的切身之痛：每接入一個新模型就要改一堆程式碼，服務商宕機時沒有自動降級方案，Token 費用如流水卻無從追蹤。LLMGateway 誕生於這些真實場景，力求以最簡潔的方式解決最普遍的問題。

---

## ✨ 核心特性

| 特性 | 說明 |
|------|------|
| 🤖 **5 種 LLM 後端支援** | 全面適配 OpenAI、DeepSeek、Claude、Gemini、Ollama |
| 🔗 **OpenAI API 相容** | 完整支援 `/v1/chat/completions` 和 `/v1/models` 端點，**無縫對接現有應用** |
| ⚖️ **三種負載平衡策略** | 支援 **輪詢（Round-Robin）**、**隨機（Random）**、**加權（Weighted）** 三種策略 |
| 🔄 **故障自動轉移** | 後端異常時自動切換至健康節點，**保障服務不中斷** |
| 🔁 **智慧重試機制** | 可設定的請求重試次數與逾時時間，提升請求成功率 |
| 📡 **串流 SSE 回應** | 完整支援 Server-Sent Events 串流輸出，**即時回傳生成內容** |
| 🚦 **滑動視窗速率限制** | 按 IP 和 API Key 雙維度限流，支援 **每分鐘 / 每小時** 兩級閾值 |
| 📊 **Token 用量統計** | 即時追蹤 Prompt / Completion Token 消耗，**精準掌控成本** |
| 📈 **內建 Web 監控儀表板** | 深色主題 UI，即時展示請求統計、後端狀態、模型用量 |
| 📝 **YAML 設定驅動** | 所有參數透過 `config.yaml` 管理，**零程式碼修改即可調整行為** |
| 🧪 **45 個單元/整合測試** | 完善的測試覆蓋，保障程式碼品質與功能穩定性 |
| 🪶 **零外部依賴** | 核心功能僅依賴 Python 標準函式庫，**部署極其輕量** |

---

## 🚀 快速開始

### 📋 環境需求

- **Python** 3.9 或更高版本
- **作業系統**：Linux / macOS / Windows
- **網路**：能存取所設定的 LLM 後端 API 位址

### 📥 安裝步驟

```bash
# 1. 複製倉庫
git clone https://github.com/gitstq/LLMGateway.git
cd LLMGateway

# 2. 複製並編輯設定檔
cp config.example.yaml config.yaml
# 使用你喜歡的編輯器修改 config.yaml，填入真實的 API Key 與後端位址

# 3. 啟動閘道器（預設讀取 config.yaml）
python -m llmgateway

# 或指定自訂設定檔路徑
python -m llmgateway --config /path/to/my.yaml

# 查看版本資訊
python -m llmgateway --version
```

### 🎯 啟動成功

啟動後你會看到類似以下的日誌輸出：

```
INFO:llmgateway:LLMGateway v1.0.0 starting...
INFO:llmgateway:Configuration loaded from config.yaml
INFO:llmgateway:Registered backend: openai-gpt4 (type=openai, models=['gpt-4', 'gpt-4o'])
INFO:llmgateway:Registered backend: deepseek (type=openai, models=['deepseek-chat'])
INFO:llmgateway:Gateway server listening on 0.0.0.0:9090
INFO:llmgateway:Dashboard server running on http://0.0.0.0:9091
```

此時：
- 🌐 API 閘道器運行在 **`http://localhost:9090`**
- 📊 監控儀表板運行在 **`http://localhost:9091`**

---

## 📖 詳細使用指南

### 🔧 設定檔詳解

設定檔 `config.yaml` 是 LLMGateway 的核心，以下是完整的設定項說明：

#### 伺服器設定

```yaml
server:
  host: "0.0.0.0"        # 監聽位址，0.0.0.0 表示所有網卡
  port: 9090              # API 閘道器連接埠
  dashboard_port: 9091    # 監控儀表板連接埠
  log_level: "INFO"       # 日誌級別：DEBUG / INFO / WARNING / ERROR
```

#### 後端設定

每個後端支援以下參數：

| 參數 | 必填 | 說明 |
|------|------|------|
| `name` | ✅ | 後端名稱，用於識別與日誌輸出 |
| `type` | ✅ | 後端類型：`openai` / `claude` / `gemini` / `ollama` |
| `base_url` | 部分 | API 基礎位址（`openai` 和 `ollama` 類型需要） |
| `api_key` | 部分 | API 金鑰（`ollama` 本地部署可不填） |
| `models` | ✅ | 該後端支援的模型清單 |
| `weight` | ❌ | 負載平衡權重，預設為 1，數值越大流量越多 |
| `timeout` | ❌ | 請求逾時時間（秒），預設 60 |
| `max_retries` | ❌ | 最大重試次數，預設 2 |

```yaml
backends:
  - name: "openai-gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4", "gpt-4o", "gpt-3.5-turbo"]
    weight: 5
    timeout: 60
    max_retries: 2

  - name: "deepseek"
    type: "openai"           # DeepSeek 相容 OpenAI 格式
    base_url: "https://api.deepseek.com"
    api_key: "sk-xxx"
    models: ["deepseek-chat", "deepseek-coder"]
    weight: 3

  - name: "claude"
    type: "claude"
    api_key: "sk-ant-xxx"
    models: ["claude-3-opus", "claude-3-sonnet"]
    weight: 3

  - name: "gemini"
    type: "gemini"
    api_key: "AIzaXXX"
    models: ["gemini-pro", "gemini-1.5-pro"]
    weight: 2

  - name: "ollama-local"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3", "codellama", "mistral"]
    weight: 1
    timeout: 120
```

#### 路由與負載平衡

```yaml
routing:
  strategy: "weighted"            # 策略：round-robin / random / weighted
  fallback: true                  # 故障時自動切換到其他後端
  health_check_interval: 30       # 健康檢查間隔（秒）
```

**策略說明：**

- **`round-robin`** —— 按順序輪流分配請求，適合後端效能相近的場景
- **`random`** —— 隨機選擇後端，適合簡單場景
- **`weighted`** —— 按權重隨機分配，權重越高被選中機率越大，適合異質後端

#### 速率限制

```yaml
rate_limit:
  enabled: true                  # 是否啟用限流
  requests_per_minute: 60        # 每個 IP/API Key 每分鐘最大請求數
  requests_per_hour: 1000        # 每個 IP/API Key 每小時最大請求數
```

#### 統計設定

```yaml
stats:
  enabled: true                  # 是否啟用統計
  retention_hours: 24            # 請求記錄保留時長（小時）
```

### 📡 API 使用範例

#### 聊天補全（非串流）

```bash
curl http://localhost:9090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "system", "content": "你是一個有幫助的助手。"},
      {"role": "user", "content": "請用一句話介紹量子運算。"}
    ],
    "temperature": 0.7,
    "max_tokens": 500
  }'
```

#### 聊天補全（串流）

```bash
curl http://localhost:9090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

#### 查看可用模型

```bash
curl http://localhost:9090/v1/models
```

#### 健康檢查

```bash
curl http://localhost:9090/health
```

### 🔑 使用 API Key 認證

透過 HTTP Header 傳遞 API Key 進行身份識別（用於限流統計）：

```bash
# 方式一：Authorization Bearer Token
curl http://localhost:9090/v1/chat/completions \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hi"}]}'

# 方式二：X-API-Key Header
curl http://localhost:9090/v1/chat/completions \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hi"}]}'
```

### 📊 存取監控儀表板

在瀏覽器中開啟 **`http://localhost:9091`**，即可查看：

- 📈 總請求數、成功率、平均延遲、Token 用量
- ⚡ 各後端健康狀態與請求統計
- 🤖 模型使用排行（按 Token 消耗排序）
- 📋 最近請求日誌（含狀態碼、延遲、錯誤資訊）

儀表板每 **3 秒** 自動重新整理資料。

### 🎯 典型使用場景

**場景一：多模型 A/B 測試**

為不同模型設定相同權重，觀察實際效果：

```yaml
backends:
  - name: "gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4"]
    weight: 1

  - name: "claude"
    type: "claude"
    api_key: "sk-ant-xxx"
    models: ["claude-3-opus"]
    weight: 1

routing:
  strategy: "weighted"
```

**場景二：本地 + 雲端混合部署**

將 Ollama 本地模型作為主用，雲端 API 作為備用：

```yaml
backends:
  - name: "local-llama"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3"]
    weight: 10              # 高權重，優先使用本地

  - name: "cloud-gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4"]
    weight: 1               # 低權重，作為備用

routing:
  strategy: "weighted"
  fallback: true            # 本地不可用時自動切換雲端
```

---

## 💡 設計思路與迭代規劃

### 🏗️ 設計理念

LLMGateway 的設計遵循以下核心原則：

1. **簡潔至上** —— 用最少的程式碼實現最完整的功能，拒絕過度工程
2. **零依賴哲學** —— 核心功能基於 Python 標準函式庫，降低部署門檻與供應鏈風險
3. **設定即行為** —— 一切可設定，無需改程式碼即可調整運行策略
4. **漸進式複雜度** —— 預設設定即可運行，進階功能按需開啟

### 🔧 技術選型原因

| 決策 | 原因 |
|------|------|
| Python 標準函式庫 `http.server` | 零依賴，滿足中小規模閘道器需求，部署簡單 |
| YAML 設定格式 | 人類可讀性強，巢狀結構清晰，社群廣泛使用 |
| 內建 YAML 解析器 | 避免強制依賴 PyYAML，同時保留可選的 PyYAML 支援 |
| 執行緒模型 | 簡單可靠，適合 I/O 密集型的代理轉發場景 |
| SSE 串流轉發 | 與 OpenAI API 行為完全一致，下游無感知 |

### 🗺️ 後續迭代計畫

- [ ] 🔐 **API Key 管理與鑑權** —— 內建 Key 生成、配額管理、權限控制
- [ ] 📊 **Prometheus 指標匯出** —— 對接 Grafana 等監控體系
- [ ] 🔄 **請求快取** —— 相同請求智慧快取，降低 API 呼叫成本
- [ ] 📝 **請求/回應日誌持久化** —— 支援寫入檔案或資料庫
- [ ] 🐳 **Docker 映像檔發布** —— 一鍵容器化部署
- [ ] 🌐 **多用戶支援** —— 使用者註冊、用量配額、獨立統計
- [ ] 🔌 **外掛系統** —— 支援自訂中介軟體（如內容過濾、日誌稽核）
- [ ] 📡 **WebSocket 支援** —— 即時雙向通訊場景

---

## 📦 打包與部署指南

### 🐍 使用 pip 安裝

```bash
cd LLMGateway
pip install .

# 安裝後可直接使用命令列工具
llmgateway --config config.yaml
```

### 🐳 Docker 部署（推薦）

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
EXPOSE 9090 9091
CMD ["python", "-m", "llmgateway", "--config", "config.yaml"]
```

```bash
# 建置映像檔
docker build -t llmgateway .

# 執行容器
docker run -d \
  -p 9090:9090 \
  -p 9091:9091 \
  -v $(pwd)/config.yaml:/app/config.yaml \
  --name llmgateway \
  llmgateway
```

### 🖥️ systemd 服務部署（Linux）

建立 `/etc/systemd/system/llmgateway.service`：

```ini
[Unit]
Description=LLMGateway API Gateway
After=network.target

[Service]
Type=simple
User=llmgateway
WorkingDirectory=/opt/llmgateway
ExecStart=/usr/bin/python3 -m llmgateway --config config.yaml
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable llmgateway
sudo systemctl start llmgateway
sudo systemctl status llmgateway
```

### 🔄 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name gateway.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:9090;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # SSE 串流支援
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }

    location /dashboard/ {
        proxy_pass http://127.0.0.1:9091/;
        proxy_set_header Host $host;
    }
}
```

### 🌐 相容環境

| 環境 | 支援情況 |
|------|----------|
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支援 |
| macOS | ✅ 完全支援 |
| Windows | ✅ 完全支援 |
| Docker | ✅ 推薦 |
| Raspberry Pi | ✅ 支援（搭配 Ollama 本地模型） |

---

## 🤝 貢獻指南

我們歡迎並感謝每一位貢獻者！無論是提交 Bug 回報、改進文件，還是貢獻程式碼，都是對專案的寶貴支持。

### 📋 提交 PR 流程

1. **Fork** 本倉庫到你的 GitHub 帳號
2. **Clone** 你的 Fork 到本地
3. 建立特性分支：`git checkout -b feature/your-feature-name`
4. 編寫程式碼並確保通過所有測試：`python -m pytest tests/`
5. 提交變更：`git commit -m "feat: 描述你的變更"`
6. 推送到遠端：`git push origin feature/your-feature-name`
7. 在 GitHub 上建立 **Pull Request**

### 📝 Commit 規範

請遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範：

```
feat: 新增功能
fix: 修復 Bug
docs: 文件更新
style: 程式碼格式調整
refactor: 程式碼重構
test: 測試相關
chore: 建置/工具鏈相關
```

### 🐛 提交 Issue

提交 Issue 時，請盡量包含以下資訊：

- **問題描述** —— 清晰描述遇到的問題
- **重現步驟** —— 如何重現該問題
- **期望行為** —— 你期望的正確行為是什麼
- **環境資訊** —— 作業系統、Python 版本、設定檔（脫敏後）
- **日誌輸出** —— 相關的錯誤日誌

---

## 📄 開源協議

本專案基於 **[MIT License](https://opensource.org/licenses/MIT)** 開源。

```
MIT License

Copyright (c) 2024 LLMGateway

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

**簡單來說**：你可以自由使用、修改、散布本專案，包括用於商業用途，唯一的要求是保留著作權宣告與許可宣告。

---

<p align="center">
  如果你覺得 LLMGateway 對你有幫助，歡迎給一個 ⭐ Star！<br>
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---
---

<a id="english"></a>

## 🎉 Introduction

**LLMGateway** is a **lightweight multi-backend LLM unified API gateway** designed for developers and teams, addressing the fragmentation challenges of integrating Large Language Models (LLMs).

### 🔍 Problem Statement

When working with multiple LLM providers, developers often face:

- 📌 Each provider uses a different API format, requiring extensive adapter code
- 📌 Switching models or providers requires large-scale refactoring of downstream applications
- 📌 Lack of unified load balancing, failover, and rate limiting mechanisms
- 📌 Token usage is difficult to track, making cost control a challenge
- 📌 Existing gateway solutions are bloated with heavy dependency stacks and complex deployments

### 🌟 Core Value

LLMGateway is built on the philosophy of **"One Entry Point, Unified Management"**. Through an OpenAI-compatible API format, it unifies five major LLM backends -- OpenAI, DeepSeek, Claude, Gemini, and Ollama -- under a single gateway. Developers only need to integrate one API endpoint to flexibly orchestrate all model resources.

### 💡 Key Differentiators

- 🪶 **Zero External Dependencies** -- Core functionality is built entirely on the Python standard library, no third-party packages required
- ⚡ **Ready Out of the Box** -- Copy the config file, start the service, deploy in two steps
- 🎨 **Built-in Dark Theme Dashboard** -- Real-time monitoring of request status, backend health, and token usage
- 🔧 **YAML Configuration Driven** -- All behaviors can be flexibly adjusted through config files, no code changes needed
- 🛡️ **Production-Grade Reliability** -- Automatic failover, sliding window rate limiting, health checks -- all included

### 🧭 Inspiration

LLMGateway was born from the real pain points of daily LLM API usage: every new model integration means rewriting adapter code, no automatic fallback when a provider goes down, and token costs flowing like water with no way to track them. This project aims to solve the most common problems in the simplest possible way.

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🤖 **5 LLM Backend Support** | Full support for OpenAI, DeepSeek, Claude, Gemini, and Ollama |
| 🔗 **OpenAI API Compatible** | Full support for `/v1/chat/completions` and `/v1/models` endpoints, **seamless integration with existing apps** |
| ⚖️ **3 Load Balancing Strategies** | **Round-Robin**, **Random**, and **Weighted** strategies |
| 🔄 **Automatic Failover** | Automatically switches to healthy nodes on backend failure, **ensuring uninterrupted service** |
| 🔁 **Smart Retry Mechanism** | Configurable request retry count and timeout to improve success rates |
| 📡 **Streaming SSE Response** | Full Server-Sent Events streaming support, **real-time content delivery** |
| 🚦 **Sliding Window Rate Limiting** | Dual-dimension rate limiting by IP and API Key, supporting **per-minute / per-hour** thresholds |
| 📊 **Token Usage Statistics** | Real-time tracking of Prompt / Completion Token consumption, **precise cost control** |
| 📈 **Built-in Web Dashboard** | Dark theme UI with real-time request statistics, backend status, and model usage |
| 📝 **YAML Configuration Driven** | All parameters managed via `config.yaml`, **adjust behavior without touching code** |
| 🧪 **45 Unit/Integration Tests** | Comprehensive test coverage ensuring code quality and stability |
| 🪶 **Zero External Dependencies** | Core functionality relies solely on the Python standard library, **ultra-lightweight deployment** |

---

## 🚀 Quick Start

### 📋 Prerequisites

- **Python** 3.9 or higher
- **OS**: Linux / macOS / Windows
- **Network**: Access to the configured LLM backend API endpoints

### 📥 Installation

```bash
# 1. Clone the repository
git clone https://github.com/gitstq/LLMGateway.git
cd LLMGateway

# 2. Copy and edit the configuration file
cp config.example.yaml config.yaml
# Edit config.yaml with your preferred editor and fill in real API keys and backend URLs

# 3. Start the gateway (reads config.yaml by default)
python -m llmgateway

# Or specify a custom configuration file path
python -m llmgateway --config /path/to/my.yaml

# Show version info
python -m llmgateway --version
```

### 🎯 Successful Startup

After starting, you should see log output similar to:

```
INFO:llmgateway:LLMGateway v1.0.0 starting...
INFO:llmgateway:Configuration loaded from config.yaml
INFO:llmgateway:Registered backend: openai-gpt4 (type=openai, models=['gpt-4', 'gpt-4o'])
INFO:llmgateway:Registered backend: deepseek (type=openai, models=['deepseek-chat'])
INFO:llmgateway:Gateway server listening on 0.0.0.0:9090
INFO:llmgateway:Dashboard server running on http://0.0.0.0:9091
```

At this point:
- 🌐 The API gateway is running on **`http://localhost:9090`**
- 📊 The monitoring dashboard is running on **`http://localhost:9091`**

---

## 📖 Detailed Usage Guide

### 🔧 Configuration Reference

The `config.yaml` file is the heart of LLMGateway. Here is a complete reference:

#### Server Configuration

```yaml
server:
  host: "0.0.0.0"        # Listen address, 0.0.0.0 for all interfaces
  port: 9090              # API gateway port
  dashboard_port: 9091    # Monitoring dashboard port
  log_level: "INFO"       # Log level: DEBUG / INFO / WARNING / ERROR
```

#### Backend Configuration

Each backend supports the following parameters:

| Parameter | Required | Description |
|-----------|----------|-------------|
| `name` | ✅ | Backend name for identification and logging |
| `type` | ✅ | Backend type: `openai` / `claude` / `gemini` / `ollama` |
| `base_url` | Partial | API base URL (required for `openai` and `ollama` types) |
| `api_key` | Partial | API key (optional for local `ollama` deployment) |
| `models` | ✅ | List of models supported by this backend |
| `weight` | ❌ | Load balancing weight, default 1, higher = more traffic |
| `timeout` | ❌ | Request timeout in seconds, default 60 |
| `max_retries` | ❌ | Maximum retry count, default 2 |

```yaml
backends:
  - name: "openai-gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4", "gpt-4o", "gpt-3.5-turbo"]
    weight: 5
    timeout: 60
    max_retries: 2

  - name: "deepseek"
    type: "openai"           # DeepSeek is OpenAI-compatible
    base_url: "https://api.deepseek.com"
    api_key: "sk-xxx"
    models: ["deepseek-chat", "deepseek-coder"]
    weight: 3

  - name: "claude"
    type: "claude"
    api_key: "sk-ant-xxx"
    models: ["claude-3-opus", "claude-3-sonnet"]
    weight: 3

  - name: "gemini"
    type: "gemini"
    api_key: "AIzaXXX"
    models: ["gemini-pro", "gemini-1.5-pro"]
    weight: 2

  - name: "ollama-local"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3", "codellama", "mistral"]
    weight: 1
    timeout: 120
```

#### Routing & Load Balancing

```yaml
routing:
  strategy: "weighted"            # Strategy: round-robin / random / weighted
  fallback: true                  # Auto-switch to other backends on failure
  health_check_interval: 30       # Health check interval (seconds)
```

**Strategy Details:**

- **`round-robin`** -- Sequential request distribution, ideal for backends with similar performance
- **`random`** -- Random backend selection, suitable for simple use cases
- **`weighted`** -- Weighted random selection, higher weight = higher probability, ideal for heterogeneous backends

#### Rate Limiting

```yaml
rate_limit:
  enabled: true                  # Enable rate limiting
  requests_per_minute: 60        # Max requests per minute per IP/API Key
  requests_per_hour: 1000        # Max requests per hour per IP/API Key
```

#### Statistics Configuration

```yaml
stats:
  enabled: true                  # Enable statistics collection
  retention_hours: 24            # Request record retention period (hours)
```

### 📡 API Usage Examples

#### Chat Completion (Non-Streaming)

```bash
curl http://localhost:9090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Explain quantum computing in one sentence."}
    ],
    "temperature": 0.7,
    "max_tokens": 500
  }'
```

#### Chat Completion (Streaming)

```bash
curl http://localhost:9090/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

#### List Available Models

```bash
curl http://localhost:9090/v1/models
```

#### Health Check

```bash
curl http://localhost:9090/health
```

### 🔑 API Key Authentication

Pass your API key via HTTP headers for identity-based rate limiting:

```bash
# Option 1: Authorization Bearer Token
curl http://localhost:9090/v1/chat/completions \
  -H "Authorization: Bearer your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hi"}]}'

# Option 2: X-API-Key Header
curl http://localhost:9090/v1/chat/completions \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "Hi"}]}'
```

### 📊 Monitoring Dashboard

Open **`http://localhost:9091`** in your browser to access:

- 📈 Total requests, success rate, average latency, token usage
- ⚡ Backend health status and request statistics
- 🤖 Model usage ranking (sorted by token consumption)
- 📋 Recent request logs (with status codes, latency, error messages)

The dashboard auto-refreshes every **3 seconds**.

### 🎯 Common Use Cases

**Use Case 1: Multi-Model A/B Testing**

Configure equal weights for different models to compare results:

```yaml
backends:
  - name: "gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4"]
    weight: 1

  - name: "claude"
    type: "claude"
    api_key: "sk-ant-xxx"
    models: ["claude-3-opus"]
    weight: 1

routing:
  strategy: "weighted"
```

**Use Case 2: Hybrid Local + Cloud Deployment**

Use Ollama local models as primary, cloud APIs as fallback:

```yaml
backends:
  - name: "local-llama"
    type: "ollama"
    base_url: "http://localhost:11434"
    models: ["llama3"]
    weight: 10              # High weight, prioritize local

  - name: "cloud-gpt4"
    type: "openai"
    base_url: "https://api.openai.com"
    api_key: "sk-xxx"
    models: ["gpt-4"]
    weight: 1               # Low weight, as backup

routing:
  strategy: "weighted"
  fallback: true            # Auto-switch to cloud when local is unavailable
```

---

## 💡 Design Philosophy & Roadmap

### 🏗️ Design Principles

LLMGateway follows these core principles:

1. **Simplicity First** -- Achieve the most complete functionality with the least code, reject over-engineering
2. **Zero Dependency Philosophy** -- Core functionality on the Python standard library, lowering deployment barriers and supply chain risk
3. **Configuration is Behavior** -- Everything is configurable, adjust runtime strategies without touching code
4. **Progressive Complexity** -- Default config works out of the box, advanced features enabled on demand

### 🔧 Technical Decisions

| Decision | Rationale |
|----------|-----------|
| Python stdlib `http.server` | Zero dependencies, sufficient for medium-scale gateway needs, simple deployment |
| YAML configuration format | Highly human-readable, clear nested structure, widely adopted in the community |
| Built-in YAML parser | Avoids mandatory PyYAML dependency while keeping optional PyYAML support |
| Threading model | Simple and reliable, well-suited for I/O-intensive proxy forwarding |
| SSE streaming forwarding | Fully consistent with OpenAI API behavior, transparent to downstream clients |

### 🗺️ Roadmap

- [ ] 🔐 **API Key Management & Auth** -- Built-in key generation, quota management, access control
- [ ] 📊 **Prometheus Metrics Export** -- Integration with Grafana and other monitoring systems
- [ ] 🔄 **Request Caching** -- Intelligent caching for identical requests, reducing API call costs
- [ ] 📝 **Request/Response Log Persistence** -- Support for writing to files or databases
- [ ] 🐳 **Docker Image Release** -- One-click containerized deployment
- [ ] 🌐 **Multi-User Support** -- User registration, usage quotas, individual statistics
- [ ] 🔌 **Plugin System** -- Custom middleware support (e.g., content filtering, audit logging)
- [ ] 📡 **WebSocket Support** -- Real-time bidirectional communication scenarios

---

## 📦 Packaging & Deployment Guide

### 🐍 Install via pip

```bash
cd LLMGateway
pip install .

# Use the CLI tool after installation
llmgateway --config config.yaml
```

### 🐳 Docker Deployment (Recommended)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
EXPOSE 9090 9091
CMD ["python", "-m", "llmgateway", "--config", "config.yaml"]
```

```bash
# Build the image
docker build -t llmgateway .

# Run the container
docker run -d \
  -p 9090:9090 \
  -p 9091:9091 \
  -v $(pwd)/config.yaml:/app/config.yaml \
  --name llmgateway \
  llmgateway
```

### 🖥️ systemd Service (Linux)

Create `/etc/systemd/system/llmgateway.service`:

```ini
[Unit]
Description=LLMGateway API Gateway
After=network.target

[Service]
Type=simple
User=llmgateway
WorkingDirectory=/opt/llmgateway
ExecStart=/usr/bin/python3 -m llmgateway --config config.yaml
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable llmgateway
sudo systemctl start llmgateway
sudo systemctl status llmgateway
```

### 🔄 Nginx Reverse Proxy

```nginx
server {
    listen 80;
    server_name gateway.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:9090;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # SSE streaming support
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }

    location /dashboard/ {
        proxy_pass http://127.0.0.1:9091/;
        proxy_set_header Host $host;
    }
}
```

### 🌐 Compatible Environments

| Environment | Support |
|-------------|---------|
| Linux (Ubuntu/Debian/CentOS) | ✅ Fully supported |
| macOS | ✅ Fully supported |
| Windows | ✅ Fully supported |
| Docker | ✅ Recommended |
| Raspberry Pi | ✅ Supported (with Ollama local models) |

---

## 🤝 Contributing

We welcome and appreciate every contributor! Whether it's submitting bug reports, improving documentation, or contributing code, every contribution is valuable.

### 📋 PR Submission Workflow

1. **Fork** this repository to your GitHub account
2. **Clone** your fork locally
3. Create a feature branch: `git checkout -b feature/your-feature-name`
4. Write code and ensure all tests pass: `python -m pytest tests/`
5. Commit your changes: `git commit -m "feat: describe your changes"`
6. Push to remote: `git push origin feature/your-feature-name`
7. Create a **Pull Request** on GitHub

### 📝 Commit Convention

Please follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
feat: New feature
fix: Bug fix
docs: Documentation update
style: Code formatting
refactor: Code refactoring
test: Test-related
chore: Build/toolchain
```

### 🐛 Submitting Issues

When submitting an issue, please include as much of the following as possible:

- **Problem Description** -- A clear description of the issue
- **Steps to Reproduce** -- How to reproduce the problem
- **Expected Behavior** -- What you expected to happen
- **Environment Info** -- OS, Python version, config file (sanitized)
- **Log Output** -- Relevant error logs

---

## 📄 License

This project is licensed under the **[MIT License](https://opensource.org/licenses/MIT)**.

```
MIT License

Copyright (c) 2024 LLMGateway

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

**In short**: You are free to use, modify, and distribute this project, including for commercial purposes. The only requirement is to retain the copyright and license notices.

---

<p align="center">
  If you find LLMGateway helpful, please consider giving it a ⭐ Star!<br>
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
