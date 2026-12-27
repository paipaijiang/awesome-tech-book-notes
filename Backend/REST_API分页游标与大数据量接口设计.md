# REST API 分页、游标与大数据量接口设计

## Offset 分页
`GET /records?page=3&page_size=50` 简单直观，但深分页可能扫描并丢弃大量记录；数据持续变化时也可能重复或遗漏。必须限制 page_size，并使用稳定排序，例如 `created_at DESC, id DESC`。

## 游标分页
`GET /records?limit=50&after=<cursor>`。游标编码上一页最后一条记录的排序键。示例 SQL：

```sql
SELECT id, created_at, payload
FROM records
WHERE (created_at, id) < (:last_time, :last_id)
ORDER BY created_at DESC, id DESC
LIMIT :limit;
```

具体比较语法按数据库调整。游标应由服务端生成并校验，避免客户端任意拼接查询条件。

## 接口契约
响应可包含 items、next_cursor、has_more 和 request_id。空结果返回空数组。明确排序规则、时间时区，以及过滤条件是否编码进游标。

## 运维关注
监控分页请求量、深分页比例、查询延迟、返回记录数和数据库扫描行数。限制最大页大小；大批量导出建议改为异步任务和对象存储下载。

## 测试用例
相同排序时间戳、多页期间插入/删除、非法游标、最后一页、超大 page_size、数据量增长后的执行计划。分页设计必须保证排序稳定并说明一致性语义。