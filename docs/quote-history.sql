-- Chỉ đọc. Mỗi dòng là một phiên bản và quyết định duyệt tương ứng (nếu có).
SELECT v.code, v.number,
       v.sent_at AT TIME ZONE 'Asia/Ho_Chi_Minh' AS sent_local,
       v.base_price, v.sale, v.cost,
       p.effective_date AS approved_price_date, p.price AS approved_unit_price,
       a.username AS approved_by,
       a.created_at AT TIME ZONE 'Asia/Ho_Chi_Minh' AS approved_local,
       a.reason
FROM versions AS v
LEFT JOIN approvals AS a ON a.version_id = v.id
LEFT JOIN prices AS p ON p.id = a.price_id
WHERE v.code = 'PC-001'
ORDER BY v.number;
