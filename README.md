# Claude Code Gateway

**突破Claude Code只能配置一个“模型提供商”的限制**，以便将手里的多中订阅都集中到Claude Code中按需灵活使用。

纯透明转发，不解析/修改流式响应体。

## 模型映射
下表仅为示例，按需配置即可。

| Claude 模型名 | 提供商 | 上游模型 | 接口地址 |
|---------------|--------|----------|----------|
| `opus-4.5` | moonshot | kimi-k2.6 | `https://api.moonshot.cn/anthropic/v1/messages` |
| `opus-4` | deepseek | deepseek-v4-pro | `https://api.deepseek.com/anthropic/v1/messages` |
| `sonnet-4` | deepseek | deepseek-v4-flash | `https://api.deepseek.com/anthropic/v1/messages` |
| `haiku-4` | deepseek | deepseek-v4-flash | `https://api.deepseek.com/anthropic/v1/messages` |
| `haiku-3.5` | vLLM | Qwen3.6 | `http://localhot:8888/v1/messages` |

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 设置环境变量
export DEEPSEEK_API_KEY="your-key"
export MOONSHOT_API_KEY="your-key"

# 启动
python gateway.py
# 监听 0.0.0.0:8080
```

或使用 `start.sh` 管理进程：

```bash
./start.sh start|stop|restart|status
```

`start.sh` 会自动加载项目目录下的 `.env` 文件（如有）。

## 使用方式

与调用标准 Anthropic API 相同，只需将 base URL 改为网关地址：

```bash
curl -X POST http://localhost:8080/v1/messages \
  -H "content-type: application/json" \
  -d '{
    "model": "opus-4",
    "max_tokens": 1024,
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

## 环境变量

| 变量 | 说明 |
|------|------|
| `DEEPSEEK_API_KEY` | DeepSeek API Key |
| `MOONSHOT_API_KEY` | Moonshot API Key |

vLLM 节点直连，无需 API Key。

## 依赖

- fastapi
- httpx
- uvicorn
