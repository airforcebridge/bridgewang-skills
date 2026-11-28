---
name: trip-route-builder
description: 用 FreeOnRoad Trip 系统创建和管理旅游路线的完整工作流。当用户要求用 Trip 创建/规划旅游线路、补充沿途酒店饭店、添加飞机火车等大交通分段、调整分段顺序、删除路线、或排查路线显示问题时使用。内置酒店饭店必备、分段单位换算、POI 接口编码等所有实战避坑规律，配合 trip MCP 连接器（25 个工具）使用。
agent_created: true
---

# Trip 路线创建助手

## 概述

本 Skill 沉淀了用 Trip MCP 连接器创建"一次到位"旅游路线的完整流程和全部已知坑点。它编排 MCP 工具，把景点、路书、大交通、酒店饭店配套一次性建对。

**Skill 与 MCP 的关系**：Skill 是方法论层（知道怎么做、按什么顺序、避开哪些坑），MCP 是能力层（25 个工具真正读写 Trip 数据），Trip 系统本身是数据层。两者互补，缺一不可。

## 何时使用

- 用户要用 Trip 创建旅游线路（自驾/飞机往返/环线等任何形式）
- 用户要补酒店、饭店、地铁站、景点库缺失的 POI
- 用户要加/改/排大交通分段（飞机、火车、高铁、邮轮）
- 用户要删除、查询路线，或排查"路线看不到""大交通不显示"等问题

## 前置依赖（分享给他人时务必确认）

本 Skill **本身不含凭证，也不能独立工作**，必须配套 Trip MCP 连接器。朋友拿到后需先完成：

1. **配置 Trip MCP 连接器**：在 `~/.workbuddy/mcp.json` 的 `mcpServers` 中加入 `trip` 项：
   ```json
   "trip": {
     "type": "streamableHttp",
     "url": "https://www.freeonroad.com/trip/Mcp/mcp.php",
     "headers": {"Authorization": "Bearer <你的token>", "X-API-Key": "<你的token>"},
     "timeout": 60000
   }
   ```
   token 需向 Trip 系统申请，各有各的，**不要把你的 token 发给朋友**——让朋友用他自己的。
2. **安装本 Skill**：解压 zip 到 `~/.workbuddy/skills/trip-route-builder/`，重启 WorkBuddy 会话后生效。
3. **确认工具上线**：用 `tools/list` 看到 25 个 `trip_*` 工具（含 `trip_add_segment`、`trip_reorder_segments`）才算就绪。若工具数不足，说明服务器端 MCP 版本旧，需先部署对应工具。

## 开始之前（必做）

1. 用 `tools/list` 确认线上工具数与名称（新增工具需部署后才上线）。
2. 查询路线一律用全量列表（`limit=100`）本地筛，**不要用中文 keyword 搜索**（接口 bug）。
3. token 从 `~/.workbuddy/mcp.json` 读取，脚本走 `scripts/trip_api.py:load_token()`，不要硬编码。

## 标准建线工作流（按顺序执行，缺一不可）

### 第 1 步：确认需求与圈子

明确出发地、目的地、天数、往返方式、出发窗口。确认归属圈子 ID（"个人旅行"圈 = 12）。**`circle_id` 必须 > 0**，否则路线建了也看不到。

### 第 2 步：规划景点并建线

- 优先用 `trip_plan_scenes` 拿真实坐标（loop 模式支持环线），但：
  - 中文城市名地理编码失败 → 改传 `经度,纬度` 坐标；
  - 自动分组不可信 → 拿返回的坐标手工重排每天景点。
- 每个景点坐标也可用 `api_poi_library.php?action=search` 实测补齐。
- 写完整路书（每日吃住行 + 预算 + 提示），调 `trip_create_ai_route`。
- 参数格式见 `references/api_reference.md` 的 route.json；直接跑 `scripts/create_route.py`。

### 第 3 步：内置酒店饭店 POI（用户明确要求，不可跳过）

**每次新建路线都必须同时带酒店、饭店配套**，不能只写景点。

1. 按四段式 `名称|城市|类型|描述` 生成清单：类型含 景点/美食/地铁站/酒店；每天最后一个酒店、倒数第二最近地铁站。AI 可直接生成，不必走豆包。
2. 写成 `pois.json`（格式见 `references/api_reference.md`），每天至少 1 酒店 + 1 美食。
3. `python scripts/poi_builder.py probe` 探测候选 → 人工核对，把高德排错序的写进 `selected`、搜不到本体的写进 `fix_poi`。
4. 写入前先 `python scripts/poi_builder.py verify <route_id>` 确认现有 POI 为空（save 是全量覆盖）。
5. `python scripts/poi_builder.py write <prefix>` 写入并回读验证。

### 第 4 步：建大交通分段（飞机/火车往返必须做）

**关键**：查看页「大交通分段详情」卡片读的是路线分段表，**不是**景点的 `arrive_mode`。只写 arrive_mode 地图会画虚线但卡片不显示飞行信息。必须建真正的分段。

1. 写 `segments.json`（格式见 `references/api_reference.md`），分段类型 drive/flight/train/cruise/transit。
2. `python scripts/segments.py build segments.json` 建段。
   - **单位铁律**：distance 单位是**米**、duration 单位是**秒**。脚本用 `distance_km`/`duration_min` 输入自动换算，别直接传公里/分钟。
   - 带 `expect_name` 路线名二次确认，防止误写。
3. 补完段后**必须重排顺序**（默认按 id 排，返程会排到去程前）：
   `python scripts/segments.py reorder <route_id> <按行程顺序的id逗号串> <路线名>`
4. `python scripts/segments.py show <route_id>` 回读确认。

### 第 5 步：验证渲染

打开查看页（`scene_route_ai_view.php?token=` 或 `?route_id=`），确认三处：景点序列与路书、「🏨 行程配套」模块、「大交通分段详情」卡片。必要时抓 HTML 校验关键词。

## 删除路线

删除不可逆，执行前：
1. 核实数据现状（用户给的删除理由有时基于缓存旧状态，比如"缺酒店饭店"其实刚补过）——先把事实告诉用户。
2. 用 `trip_delete_route` + `expect_name` 精确二次确认，只删指定路线。
3. 删后核实路线消失、POI 关联清零、其他路线完好。

## 资源

- `scripts/trip_api.py` — 公共库：凭证读取、MCP 调用、POI 搜索（限速重试）、quote 编码 POST。所有脚本 import 它。
- `scripts/create_route.py` — 通用建线（读 route.json）。
- `scripts/poi_builder.py` — POI 探测/挑选/写入/回读（读 pois.json）。
- `scripts/segments.py` — 大交通建段/重排/回读（读 segments.json）。
- `references/api_reference.md` — 完整工具清单、无鉴权接口、配置文件格式。**需要工具参数或配置格式时读它。**
- `references/quirks.md` — 全部调试避坑规律（含根因）。**遇到报错、异常显示、接口失败时先读它。**
