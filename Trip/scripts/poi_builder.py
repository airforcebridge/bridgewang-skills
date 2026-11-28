# -*- coding: utf-8 -*-
"""通用路线 POI 构建器：探测候选 → 人工挑选 → 写入路线关联 → 回读验证。

POI 清单写成 pois.json（与脚本同目录），格式见 references/api_reference.md。
用法：
  python poi_builder.py probe                # 探测高德候选，输出 <prefix>_poi_probe.json
  python poi_builder.py write <prefix>       # 按 SELECTED/FIX_POI 写入并回读
  python poi_builder.py verify <route_id>    # 回读某路线现有 POI（写入前确认是否为空）
"""
import json
import os
import sys
import time
from trip_api import ROUTE_POI, http_json, search_poi

BASE = os.path.dirname(os.path.abspath(__file__))


def load_config():
    """读取 pois.json（可由用户按需生成）。"""
    path = os.path.join(BASE, "pois.json")
    if not os.path.exists(path):
        raise SystemExit("缺少 pois.json。格式见 references/api_reference.md。")
    return json.load(open(path, encoding="utf-8"))


def probe():
    cfg = load_config()
    prefix = cfg.get("prefix", "route")
    route_id = cfg["route_id"]
    pois = cfg["pois"]
    out = []
    for item in pois:
        day = item["day"]
        name = item["name"]
        city = item["city"]
        ptype = item["type"]
        data, msg = search_poi(name, city, ptype)
        print("D%-2d [%s] %-26s %-6s 候选%d %s" %
              (day, ptype, name, city, len(data), msg))
        for i, p in enumerate(data[:4]):
            print("   %d) %s | %s,%s | %s" %
                  (i, p.get("name"), p.get("lat"), p.get("lng"),
                   p.get("address", "")[:34]))
        out.append({"day": day, "name": name, "city": city, "type": ptype,
                    "candidates": data[:4]})
        time.sleep(1.3)
    path = os.path.join(BASE, prefix + "_poi_probe.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n探测结果已存", path, "（route_id=%s，共 %d 条）" % (route_id, len(out)))


def write(prefix):
    cfg = load_config()
    route_id = cfg["route_id"]
    SELECTED = cfg.get("selected", {})
    FIX_POI = cfg.get("fix_poi", {})
    probe_file = os.path.join(BASE, prefix + "_poi_probe.json")
    items = json.load(open(probe_file, encoding="utf-8"))

    pois = []
    for item in items:
        key = "%d|%s" % (item["day"], item["name"])
        cand = item["candidates"]
        if key in FIX_POI:
            cand = [FIX_POI[key]]
        if not cand:
            print("跳过(无候选)", item["name"])
            continue
        idx = int(SELECTED.get(key, 0))
        if idx >= len(cand):
            idx = 0
        p = cand[idx]
        lat, lng = float(p.get("lat") or 0), float(p.get("lng") or 0)
        if lat <= 0 or lng <= 0:
            print("跳过(无坐标)", item["name"])
            continue
        tel = p.get("tel", "")
        if isinstance(tel, list):
            tel = ";".join(str(x) for x in tel)
        pois.append({
            "name": item["name"], "city": item["city"], "type": item["type"],
            "lat": lat, "lng": lng, "address": p.get("address", ""),
            "tel": str(tel), "rating": str(p.get("rating", "")),
            "photos": p.get("photos", [])[:3], "id": p.get("amap_poiid", ""),
            "day_num": item["day"],
        })
    print("\n待写入 POI 数:", len(pois))
    r = http_json(ROUTE_POI + "?action=save&route_id=%d" % route_id,
                  {"action": "save", "route_id": str(route_id),
                   "pois": json.dumps(pois, ensure_ascii=False)})
    print("写入结果:", json.dumps(r, ensure_ascii=False))
    check = verify(route_id, quiet=True)
    print("回读条数:", len(check.get("data", [])))


def verify(route_id, quiet=False):
    r = http_json(ROUTE_POI + "?action=get&route_id=%s&_t=1" % route_id)
    if not quiet:
        from collections import Counter
        data = r.get("data", [])
        print("route %s 现有 POI: %d 条" % (route_id, len(data)))
        print("按类型:", dict(Counter(p["type"] for p in data)))
        for p in data[:20]:
            print("  D%-2s [%s] %s" % (p.get("day_num"), p.get("type"), p["name"]))
    return r


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "probe"
    if mode == "probe":
        probe()
    elif mode == "write":
        write(sys.argv[2] if len(sys.argv) > 2 else "route")
    elif mode == "verify":
        verify(sys.argv[2] if len(sys.argv) > 2 else "0")
    else:
        print("unknown mode:", mode)
