import asyncio, json, re, ipaddress, socket
from urllib.parse import urlsplit
import httpx
from aiohttp import web
from server import PromptServer
from . import vault

WEB_DIRECTORY = "./web"


class PromptDesk:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt": (
                    "STRING",
                    {
                        "multiline": True,
                        "default": "anime illustration, white lighthouse on a rocky island, clear blue sky, turquoise sea",
                    },
                )
            }
        }

    RETURN_TYPES = ("STRING",)
    FUNCTION = "emit"
    CATEGORY = "Anima"

    def emit(self, prompt):
        return (prompt,)


NODE_CLASS_MAPPINGS = {"AnimaPromptDesk": PromptDesk}
NODE_DISPLAY_NAME_MAPPINGS = {"AnimaPromptDesk": "Anima · 云端写词"}
import uuid

SESSION = "ses_" + uuid.uuid4().hex
GO = "https://opencode.ai/inference/go/v1"
GO_CHAT = "https://opencode.ai/inference/go/openai/v1"


def endpoints(url):
    base = url.rstrip("/")
    for suffix in ("/chat/completions", "/models"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
            break
    if base in (
        GO,
        GO_CHAT,
        "https://opencode.ai/zen/go/v1",
        "https://opencode.ai/inference/go",
    ):
        return GO + "/models", GO_CHAT + "/chat/completions", True
    if not urlsplit(base).path:
        base += "/v1"
    return base + "/models", base + "/chat/completions", False


async def call(d):
    url = d["url"].strip().rstrip("/")
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or not u.hostname
        or u.username
        or u.password
        or u.query
        or u.fragment
    ):
        raise ValueError("请填写 HTTPS API 根地址，如 https://example.com/v1")
    action = d.get("credential")
    if action:
        if action == "forget":
            vault.forget(url)
        elif action == "save":
            vault.save(url, d.get("key", "").strip())
        return {"saved": bool(vault.read(url))}
    ips = await asyncio.get_running_loop().getaddrinfo(
        u.hostname, u.port or 443, type=socket.SOCK_STREAM
    )
    if not ips or any(not ipaddress.ip_address(i[4][0]).is_global for i in ips):
        raise ValueError("仅支持公网 HTTPS 接口")
    key = d.get("key", "").strip() or vault.read(url)
    headers = {"Authorization": "Bearer " + key} if key else {}
    listing, completion, go = endpoints(url)
    async with httpx.AsyncClient(timeout=100, follow_redirects=False) as client:

        async def send(path, payload=None, h=None):
            hdr = dict(headers if h is None else h)
            if go:
                hdr["x-opencode-session"] = SESSION
            res = await client.request(
                "POST" if payload else "GET", path, headers=hdr, json=payload
            )
            if not res.is_success:
                detail = ""
                try:
                    obj = res.json()
                    err = obj.get("error", obj)
                    detail = (
                        err.get("message", "") if isinstance(err, dict) else str(err)
                    )
                except Exception:
                    pass
                detail = str(detail or "请检查接口、密钥和模型权限")
                if key:
                    detail = detail.replace(key, "***")
                detail = re.sub(r"(?i)(bearer +|sk-)[a-z0-9_.-]+", "***", detail)
                raise ValueError(f"上游 HTTP {res.status_code} · {detail[:140]}")
            return res.json()

        if d.get("list"):
            data = await send(listing, h={} if go else headers)
            out = []
            for m in data.get("data", []):
                kind = "chat-completions"
                if go and m.get("type") != "chat":
                    continue
                out.append(dict(id=m["id"], kind=kind))
            return {"models": out}
        model = d["model"]
        if not key or not model:
            raise ValueError("请填写 API Key 并选择模型")
        system = "You are a strict image prompt translator. Translate to English without adding, dropping or changing details. Respect literal text, formatting, weights, negatives and spatial relationships. Output only the translated prompt."
        text = d.get("text", "").strip()
        if not text:
            raise ValueError("请输入画面描述")
        r = await send(
            completion,
            dict(
                model=model,
                messages=[
                    dict(role="system", content=system),
                    dict(role="user", content=text),
                ],
            ),
        )
        result = r["choices"][0]["message"]["content"]
        result = re.sub(r"<think>.*?</think>", "", result or "", flags=re.S).strip()
        if not result:
            raise ValueError("没有收到有效提示词，请切换模型")
        return {"prompt": result}


@PromptServer.instance.routes.post("/anima-desk/run")
async def route(req):
    if (
        req.remote not in ("127.0.0.1", "::1")
        or req.content_type != "application/json"
        or urlsplit(req.headers.get("Origin", "")).netloc != req.host
    ):
        raise web.HTTPForbidden()
    if req.host.split(":")[0] not in ("localhost", "127.0.0.1"):
        raise web.HTTPForbidden()
    try:
        data = await req.json()
        result = await call(data)
        if "prompt" in result and data.get("key", "").strip():
            vault.save(data["url"].strip().rstrip("/"), data["key"].strip())
            result["saved"] = True
        return web.json_response(result)
    except ValueError as e:
        return web.json_response(
            {"error": str(e) if type(e) == ValueError else "请检查接口返回格式"},
            status=400,
        )
    except Exception:
        return web.json_response(
            {"error": "请求失败，请检查网络、模型或接口格式"}, status=502
        )
