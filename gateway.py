import os
import logging
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse

log = logging.getLogger("gateway")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

app = FastAPI(title="LLM Gateway")

# Providers
PROVIDERS = {
    "deepseek": {
        "url": "https://api.deepseek.com/anthropic/v1/messages",
        "api_key": os.getenv("DEEPSEEK_API_KEY"),
        "auth_header": "x-api-key",
    },
    "moonshot": {
        "url": "https://api.moonshot.cn/anthropic/v1/messages",
        "api_key": os.getenv("MOONSHOT_API_KEY"),
        "auth_header": "x-api-key",
    },
    "vllm": {
        "url": "http://localhost:8888/v1/messages",
        "api_key": None,
        "auth_header": "Authorization",
        "auth_prefix": "Bearer",
    },
}

# Claude model name -> (provider, upstream model)
MODEL_MAP = {
    "opus-4.5": ("moonshot", "kimi-k2.6"),
    "opus-4": ("deepseek", "deepseek-v4-pro"),
    "sonnet-4": ("deepseek", "deepseek-v4-flash"),
    "haiku-4": ("deepseek", "deepseek-v4-flash"),
    "haiku-3.5": ("vllm", "Qwen3.6"),
}

client = httpx.AsyncClient(timeout=600.0)


@app.post("/v1/messages")
async def proxy(request: Request):
    payload = await request.json()
    model_id = payload.get("model")

    mapping = MODEL_MAP.get(model_id)
    if not mapping:
        log.warning("unknown model requested: %s", model_id)
        return JSONResponse(
            content={"error": f"unknown model: {model_id}"},
            status_code=400,
        )

    provider_name, upstream_model = mapping
    prov = PROVIDERS[provider_name]

    payload["model"] = upstream_model

    headers = {
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    auth_value = prov["api_key"]
    if auth_value:
        if prov.get("auth_prefix"):
            auth_value = f"{prov['auth_prefix']} {auth_value}"
        headers[prov["auth_header"]] = auth_value

    req = client.build_request(
        "POST",
        prov["url"],
        json=payload,
        headers=headers,
    )
    resp = await client.send(req, stream=True)

    # If upstream returns an error, read & log the body instead of blind-streaming
    if resp.status_code != 200:
        body = await resp.aread()
        await resp.aclose()
        log.error(
            "upstream %s error: model=%s provider=%s status=%d body=%s",
            provider_name, model_id, resp.status_code, body.decode(errors="replace"),
        )
        return JSONResponse(
            content={"error": f"upstream {provider_name} returned {resp.status_code}"},
            status_code=resp.status_code,
        )

    async def iter_response():
        try:
            async for chunk in resp.aiter_raw():
                yield chunk
        except httpx.StreamConsumed:
            pass
        except Exception as e:
            log.error("stream error: model=%s provider=%s err=%s", model_id, provider_name, e)
        finally:
            await resp.aclose()

    return StreamingResponse(
        iter_response(),
        status_code=resp.status_code,
        headers=dict(resp.headers),
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
