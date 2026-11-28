# Trip API 与工具参考

## 凭证

Trip MCP token 从 `~/.workbuddy/mcp.json` 的 `mcpServers.trip.headers` 读取（`X-API-Key` 或 `Authorization: Bearer xxx`），脚本统一走 `trip_api.py:load_token()`，**不要硬编码**。

线上 MCP 端点：`https://www.freeonroad.com/trip/Mcp/mcp.php`（streamableHttp，JSON-RPC + SSE 返回）。

## MCP 工具清单（截至 2026-11-29，共 25 个）

每次会话先用 `tools/list` 确认实际工具数（新增工具需部署 mcp_lib.php / manifest / selftest 后才上线）。

| 类别 | 工具 | 用途 / 要点 |
|---|---|---|
| 查询 | `trip_list_routes` / `trip_search_routes` / `trip_get_route` | `keyword` 搜中文会返回 0（接口 bug），用 limit 全量列表再本地筛 |
| 查询 | `trip_get_track` / `trip_find_photos_near` / `trip_list_photos` / `trip_get_photo` | 轨迹与照片 |
| 规划 | `trip_plan_scenes` | 中文城市名地理编码会失败 → 用 `经度,纬度` 坐标传参；自动分组质量差 → 手工重排；loop 模式支持环线 |
| 建线 | `trip_create_ai_route` | 关键参数：`route_name` / `circle_id`(必须>0) / `scenes[]` / `ai_route_book` / `route_desc` / `total_distance_km` / `est_play_hours`；scenes 元素需含 `name,scene_name,city,scene_city,lat,lng,scene_lat,scene_lng,day_num`，可选 `arrive_mode` |
| 建线 | `trip_create_route` / `trip_add_waypoint` | 简单路线；`circle_id=0` 会被拒（已改 MCP）；`trip_add_waypoint` 不传 segment_id 会失败 |
| 分段 | `trip_add_segment` | 建大交通段；type: drive/flight/train/cruise/transit；**distance 单位米、duration 单位秒**；带 `expect_name` 二次确认 |
| 分段 | `trip_reorder_segments` | 按 `segment_ids` 数组顺序重排；必须含全部现有段、无重复；带 `expect_name` |
| 分段 | `trip_set_arrive_mode` / `trip_add_scene` | 景点级 arrive_mode（只影响地图虚线，不影响大交通卡片） |
| 删除 | `trip_delete_route` | 精确 route_id + `expect_name` 二次确认；仅创建人可删；照片只解绑不删 |
| 主题 | `trip_list_themes` / `trip_get_theme_points` / `trip_checkin` | 打卡主题与集章 |
| 导出 | `trip_export_kmz` | KMZ 导航导出 |

## 无鉴权 Web 接口

| 接口 | 用途 | 关键点 |
|---|---|---|
| `citywalk/Common/Customized/api_poi_library.php?action=search&name=&city=&type=` | 补 POI 真实坐标/地址/电话/高德 ID/图片。type: hotel/food/metro/scenic | 无鉴权；高德 QPS 限流需退避重试；每条间隔 ≥1.3s |
| `trip/api_route_poi.php?action=get\|save&route_id=` | 读写路线 POI 关联 | 无鉴权；**POST 必须逐个 `quote` 编码**（服务端 rawurldecode，`urlencode` 的 `+` 会静默失败 recv=0） |
| `trip/api_route_planning.php?type=transit` | 市内公交/步行方案 | 已加跨城 >50km 拦截（部署后） |
| `trip/scene_route_ai_view.php?token=` / `?route_id=` | 查看页 | 「大交通分段详情」卡片读 route_segment 表；「🏨 行程配套」读 api_route_poi |

## 配置文件格式（脚本输入）

### pois.json（POI 清单）

```json
{
  "prefix": "route23",
  "route_id": 23,
  "pois": [
    {"day": 1, "name": "三亚亚龙湾红树林度假酒店", "city": "三亚", "type": "hotel"},
    {"day": 1, "name": "第一市场夜市", "city": "三亚", "type": "food"}
  ],
  "selected": {"1|三亚亚龙湾红树林度假酒店": 2},
  "fix_poi": {
    "7|文昌喜来登酒店": {
      "name": "文昌鲁能希尔顿酒店", "lat": 19.64, "lng": 110.99,
      "address": "龙楼镇紫微路28号", "tel": "", "rating": "",
      "amap_poiid": "B0FFF5N5KV", "photos": [], "type": "hotel", "city": "文昌"
    }
  }
}
```

- `selected`：高德把非本体排前面时，指定正确候选 index（0 起）
- `fix_poi`：搜不到本体时，用实测存在的店替换（key 为 `day|name`）
- 每天至少 1 酒店 + 1 美食；D1/D10 机场日也要配

### route.json（建线配置）

```json
{
  "route_name": "春节前南下暖冬｜三亚飞机往返10日深度游",
  "circle_id": 12,
  "route_desc": "……",
  "ai_route_book": "# 路书标题\n\n## 每日行程\n……",
  "total_distance_km": 688.4,
  "est_play_hours": 70,
  "scenes": [
    {"name": "亚龙湾", "scene_name": "亚龙湾", "province": "海南", "city": "三亚",
     "scene_city": "三亚", "lat": 18.235, "lng": 109.649,
     "scene_lat": 18.235, "scene_lng": 109.649, "day_num": 1, "arrive_mode": "flight"}
  ]
}
```

### segments.json（大交通配置）

```json
{
  "route_id": 23,
  "expect_name": "春节前南下暖冬｜三亚飞机往返10日深度游",
  "segments": [
    {"type": "flight", "from_name": "天津滨海国际机场", "from_city": "天津",
     "to_name": "三亚凤凰国际机场", "to_city": "三亚",
     "segment_name": "D1 天津飞三亚", "transport_info": "直飞约4.5h",
     "duration_min": 270, "distance_km": 2480},
    {"type": "train", "from_name": "海口东站", "from_city": "海口",
     "to_name": "三亚站", "to_city": "三亚",
     "segment_name": "D10 海口→三亚环岛高铁", "duration_min": 100, "distance_km": 300}
  ]
}
```

脚本用 `duration_min`/`distance_km`（人读单位），内部自动 ×60 / ×1000 转成秒/米。
