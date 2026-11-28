# -*- coding: utf-8 -*-
"""Trip 公共 API 库：凭证读取、MCP 调用、POI 搜索与写入。

所有脚本 import 本模块，避免重复实现。凭证不硬编码，统一从 ~/.workbuddy/mcp.json 读取。
"""
import json
import os
import ssl
import time
import urllib.parse
import urllib.request

MCP_URL = "https://www.freeonroad.com/trip/Mcp/mcp.php"
POI_LIB = "https://www.freeonroad.com/citywalk/Common/Customized/api_poi_library.php"
ROUTE_POI = "https://www.freeonroad.com/trip/api_route_poi.php"
CTX = ssl._create_unverified_context()

# 建段单位换算（铁律）：distance 单位米，duration 单位秒
KM = 1000
MIN = 60
HOUR = 3600


def load_token():
    """从 WorkBuddy 的 mcp.json 读取 Trip MCP token（不硬编码）。"""
    path = os.path.join(os.path.expanduser("~"), ".workbuddy", "mcp.json")
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    headers = cfg["mcpServers"]["trip"]["headers"]
    tok = headers.get("X-API-Key") or headers.get("Authorization", "").replace("Bearer ", "")
    if not tok or not tok.startswith("trip_mcp_"):
        raise RuntimeError("Trip token 读取失败，请检查 ~/.workbuddy/mcp.json 的 mcpServers.trip.headers")
    return tok


def mcp_call(tool_name, arguments, token=None):
    """调用 Trip MCP 工具，自动处理 JSON-RPC 与 SSE 两种返回。"""
    token = token or load_token()
    payload = {
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream",
                 "Authorization": "Bearer " + token,
                 "X-API-Key": token},
        method="POST",
    )
    raw = urllib.request.urlopen(req, context=CTX, timeout=90).read().decode("utf-8", "ignore")
    if raw.lstrip().startswith("event:") or "\ndata:" in raw:
        raw = "".join(ln[5:].strip() for ln in raw.splitlines() if ln.startswith("data:"))
    return json.loads(raw)


def mcp_text(result):
    """从 MCP 返回中提取 content 文本并解析为 dict。"""
    content = result.get("result", {}).get("content", [])
    txt = "".join(x.get("text", "") for x in content if x.get("type") == "text")
    try:
        return json.loads(txt)
    except Exception:
        return {"_raw": txt}


def mcp_tools(token=None):
    """列出线上全部工具名（用于部署后验证工具是否上线）。"""
    token = token or load_token()
    payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    req = urllib.request.Request(
        MCP_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream",
                 "Authorization": "Bearer " + token, "X-API-Key": token},
        method="POST")
    raw = urllib.request.urlopen(req, context=CTX, timeout=60).read().decode("utf-8", "ignore")
    if raw.lstrip().startswith("event:") or "\ndata:" in raw:
        raw = "".join(ln[5:].strip() for ln in raw.splitlines() if ln.startswith("data:"))
    return json.loads(raw).get("result", {}).get("tools", [])


def http_json(url, data=None):
    """HTTP 请求。POST 用 quote 逐个编码（服务端 rawurldecode，urlencode 的 + 会静默失败）。"""
    if data is not None:
        parts = ["%s=%s" % (urllib.parse.quote(str(k), safe=""),
                            urllib.parse.quote(str(v), safe=""))
                 for k, v in data.items()]
        req = urllib.request.Request(url, data="&".join(parts).encode("utf-8"), method="POST")
    else:
        req = urllib.request.Request(url)
    req.add_header("User-Agent", "Mozilla/5.0")
    with urllib.request.urlopen(req, context=CTX, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def search_poi(name, city, ptype):
    """POI 搜索，带高德 QPS 限流退避重试。ptype: hotel/food/metro/scenic。"""
    url = POI_LIB + "?" + urllib.parse.urlencode(
        {"action": "search", "name": name, "city": city, "type": ptype})
    data, msg = [], ""
    for attempt in range(4):
        try:
            r = http_json(url)
            data = r.get("data") or []
            msg = r.get("msg", "")
            if data or "QPS" not in msg:
                break
        except Exception as e:
            msg = str(e)
        time.sleep(2.5 * (attempt + 1))
    return data, msg
