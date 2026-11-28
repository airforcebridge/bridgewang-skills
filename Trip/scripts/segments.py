# -*- coding: utf-8 -*-
"""大交通分段管理：建段 + 重排顺序 + 回读。

关键铁律：
1. 「大交通」卡片读路线分段表(route_segment)，不是景点 arrive_mode；必须建真正的 segment。
2. distance 单位是米，duration 单位是秒（脚本用 km/min 参数自动换算，别直接传公里/分钟）。
3. 分段默认按 sort_order,id 排序；补段后用 reorder 按行程顺序排好。
用法：
  python segments.py build segments.json     # 按配置建段
  python segments.py reorder <route_id> <id1,id2,...> <路线名>   # 按行程顺序重排
  python segments.py show <route_id>         # 回读分段
"""
import json
import sys
from trip_api import mcp_call, mcp_text, KM, MIN, HOUR


def coords(poi_name, city, ptype="scenic"):
    """临时查坐标，机场/车站用 scenic 类型搜索。"""
    from trip_api import search_poi
    data, _ = search_poi(poi_name, city, ptype)
    if not data:
        raise SystemExit("坐标查不到: %s / %s" % (poi_name, city))
    p = data[0]
    return float(p["lat"]), float(p["lng"])


def build(path):
    cfg = json.load(open(path, encoding="utf-8"))
    route_id = cfg["route_id"]
    expect_name = cfg.get("expect_name")
    for seg in cfg["segments"]:
        frm, to = seg["from_name"], seg["to_name"]
        fl = seg.get("from_lat")
        tl = seg.get("to_lat")
        if fl is None:
            fl, fgl = coords(frm, seg.get("from_city", ""), "scenic")
        else:
            fgl = seg["from_lng"]
        if tl is None:
            tl, tlg = coords(to, seg.get("to_city", ""), "scenic")
        else:
            tlg = seg["to_lng"]
        args = {
            "route_id": route_id,
            "type": seg["type"],
            "from_name": frm, "from_lat": fl, "from_lng": fgl,
            "to_name": to, "to_lat": tl, "to_lng": tlg,
            "segment_name": seg.get("segment_name", ""),
            "transport_info": seg.get("transport_info", ""),
            "notes": seg.get("notes", ""),
            "duration": int(round(seg.get("duration_min", 0) * MIN)),
            "distance": seg.get("distance_km", 0) * KM,
        }
        if expect_name:
            args["expect_name"] = expect_name
        print("建段:", seg.get("segment_name", frm + "->" + to),
              "| type=", seg["type"],
              "| %s km / %s min" % (seg.get("distance_km"), seg.get("duration_min")))
        res = mcp_call("trip_add_segment", args)
        print("  ", json.dumps(mcp_text(res), ensure_ascii=False)[:500])


def reorder(route_id, ids_csv, expect_name=None):
    ids = [int(x) for x in ids_csv.split(",")]
    args = {"route_id": int(route_id), "segment_ids": ids}
    if expect_name:
        args["expect_name"] = expect_name
    res = mcp_call("trip_reorder_segments", args)
    print("重排结果:", json.dumps(mcp_text(res), ensure_ascii=False)[:800])


def show(route_id):
    res = mcp_call("trip_get_route", {"route_id": int(route_id)})
    d = mcp_text(res)
    print("分段（按显示顺序）:")
    for s in d.get("segments", []):
        dist = s.get("distance")
        dur = s.get("duration")
        dist_s = ("%.0f km" % (dist / KM)) if dist else "-"
        dur_s = ("%d min" % round(dur / MIN)) if dur else "-"
        print("  id=%s | %s | %s | %s / %s" %
              (s.get("segment_id"), s.get("segment_name"), s.get("type"), dist_s, dur_s))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "show"
    if mode == "build":
        build(sys.argv[2] if len(sys.argv) > 2 else "segments.json")
    elif mode == "reorder":
        reorder(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    elif mode == "show":
        show(sys.argv[2] if len(sys.argv) > 2 else "0")
    else:
        print("unknown mode:", mode)
