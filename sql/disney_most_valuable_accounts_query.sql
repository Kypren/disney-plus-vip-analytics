SELECT DISTINCT
  e.accountid,
  a.item.fullname.s AS full_name,
  a.item.country.s AS country,
  a.item.status.s AS account_status,
  a.item.createdat.s AS created_at,
  e.count_month,
  e.sum_amount
FROM disney_db.etl_output e
JOIN disney_db.ddb_accounts_data a
  ON e.accountid = a.item.accountid.s
ORDER BY e.sum_amount DESC;