# 调试避坑库（血泪规律）

这些规律来自反复踩坑，每条都注明**根因**和**做法**。遇到对应现象先查这里。

## 一、建线与归属

1. **路线必须归属圈子**：`circle_id=0` 的公开路线不进任何圈子列表，用户看不到，表现为"创建成功但系统里找不到"。MCP 已改成强制 `circle_id>0`，创建前先确认目标圈子 ID（"个人旅行"圈是 12）。

2. **`trip_search_routes` 的中文 keyword 返回 0**：接口匹配有 bug。查路线用 `limit=100` 全量列表再本地筛，不要信 keyword 结果。删除/修改前这一步尤其重要。

3. **`trip_add_waypoint` 不稳**：不传 segment_id 实测失败。要建结构完整路线用 `trip_create_ai_route`，别逐个加途经点。

4. **`trip_plan_scenes` 三大坑**：
   - 中文城市名地理编码失败 → 用 `经度,纬度` 字符串传参（如 `117.0,36.65`）。
   - 自动景点分组质量差（会把整个海南塞进同一天、某天出现 1900km 跨度）→ 拿它返回的真实坐标，按地理常识手工重排每天景点。
   - loop 环线模式可用，但只负责轨迹，不负责合理分组。

5. **`trip_create_ai_route` 曾报"没有有效景点"**：根因是 MCP 的 `mcp.php` 只浅转 arguments，`scenes` 元素成了 stdClass，`is_array()` 判断失败。已修为递归转换（若换服务器部署旧版会复现）。

## 二、POI（酒店/饭店/景点）

6. **新建路线必须内置酒店饭店**（用户明确要求的默认规则，不可选）：按 `scene_route_ai.php` 豆包提示词的四段式 `名称|城市|类型|描述`（类型：景点/美食/地铁站/酒店；每天最后一个酒店、倒数第二地铁站）生成清单 → `api_poi_library.php` 补坐标 → `api_route_poi.php?action=save` 写入 → 查看页自动出「🏨 行程配套」。AI 可直接生成清单，不必走豆包。

7. **POST 编码必须用 `quote` 不能用 `urlencode`**：`api_route_poi.php` 用 `rawurldecode` 解 POST，`urlencode` 把空格编成 `+`，`rawurldecode` 不认 → JSON 解析失败 → `recv=0` 且**静默不报错**。用 `urllib.parse.quote(str, safe='')` 逐个编码每个参数值。

8. **高德 QPS 限流**：批量探测搜索太快会返回空候选（msg 含 QPS）。每条间隔 ≥1.3s，失败退避 `2.5*(attempt+1)` 秒重试 4 次。空候选先怀疑限流，别急着改关键词。

9. **酒店名过时 / 高德排错序**：
   - 过时酒店名（老饭店已不存在）搜不到本体 → 换成候选里实测存在的连锁店（保留城市位置合理）。
   - 高德常把大堂吧/别墅/分店排在本体前面 → 用 `selected` 指定正确候选 index。
   - 关键词去掉括号和"店"后缀更容易命中。

10. **写入前先回读确认**：`api_route_poi.php?action=get` 看现有 POI 是否为空。save 是全量覆盖，非空会误删。

## 三、大交通分段

11. **「大交通」卡片读的是路线分段表（route_segment），不是景点的 `arrive_mode`**：`arrive_mode=flight` 只写进景点表，地图会画虚线，但卡片**不会**显示飞行信息。必须调 `trip_add_segment` 建真正的分段。

12. **分段单位：distance=米、duration=秒**：直接传公里/分钟会让页面显示错乱（如 300km 高铁显示成 0.3km/1min）。脚本用 `duration_min`/`distance_km` 输入，内部换算。

13. **分段顺序按 `sort_order ASC, id ASC`**：补段时默认 sort_order，就按 id 排，返程段容易排到去程段前面。补完段必须调 `trip_reorder_segments` 按行程顺序重排（如 `[24飞三亚, 26高铁, 25飞天津]`）。

14. **网页建段接口要登录 cookie**，MCP token 用不了；本地 sessions.json 会过期。所以建段只能走 MCP 工具（`trip_add_segment`/`trip_reorder_segments`）。

15. **新建工具需部署才上线**：新增 MCP 工具后本地改 mcp_lib.php + manifest + selftest，语法检查通过，必须让用户部署 3 个文件到 `/trip/Mcp/`，用户说"部署好了"后先用 `tools/list` 验证工具数，再调用。

## 四、前端显示 bug

16. **跨城"步行 306 公里"**：查看页给每对相邻景点无条件挂「🚌 查公交/步行」按钮，调高德**市内公交**接口查跨城路线，把整段标成 walk。已在后端 `api_route_planning.php` 加 >50km 拦截 + 查看页 `scene_route_ai_view.php` 按钮按距离隐藏（部署后生效）。这类已固化的修复不需要在 Skill 里重复提醒。

17. **keyword 搜索、地理编码、QPS 这类"接口 bug"是长期存在的**，不要以为是偶发，直接按规避方式做。

## 五、删除操作

18. **删除不可逆，务必二次确认**：`trip_delete_route` 带 `expect_name` 精确确认。删除前先核实数据现状——用户提的删除理由有时基于缓存看到的旧状态（如"缺酒店饭店"其实刚补过），应先核实再让用户确认。照片只解绑不删，POI 库公共数据不受影响。
