# -*- coding: utf-8 -*-
"""通用 AI 路线创建器：从 route.json 读取配置，调 trip_create_ai_route 建线。

route.json 格式见 references/api_reference.md。铁律：circle_id 必须 > 0（否则路线不可见）。
"""
import json
import os
import sys
from trip_api import mcp_call, mcp_text

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    path = os.path.join(BASE, "route.json" if len(sys.argv) < 2 else sys.argv[1])
    cfg = json.load(open(path, encoding="utf-8"))
    circle_id = int(cfg.get("circle_id", 0))
    if circle_id <= 0:
        raise SystemExit("铁律：circle_id 必须 > 0，否则路线建了也不在圈子列表可见。")
    scenes = cfg["scenes"]
    args = {
        "route_name": cfg["route_name"],
        "circle_id": circle_id,
        "scenes": scenes,
        "ai_route_book": cfg["ai_route_book"],
        "route_desc": cfg.get("route_desc", ""),
        "total_distance_km": cfg.get("total_distance_km", 0),
        "est_play_hours": cfg.get("est_play_hours", 0),
    }
    print("路线名:", args["route_name"], "| 圈子:", circle_id,
          "| 景点数:", len(scenes), "| 路书字数:", len(args["ai_route_book"]))
    res = mcp_call("trip_create_ai_route", args)
    text = mcp_text(res)
    print("建线结果:", json.dumps(text, ensure_ascii=False)[:3000])
    return text


if __name__ == "__main__":
    main()
