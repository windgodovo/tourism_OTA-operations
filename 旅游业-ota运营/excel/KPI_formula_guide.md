# KPI 公式速查（Excel）

## A公司案例（酒店收益）

- 点击率 CTR (Click-Through Rate) = clicks / impressions
- 转化率 CVR (Conversion Rate) = bookings / clicks
- 取消率 CR (Cancellation Rate) = cancelled_bookings / bookings
- 入住率 OCC (Occupancy) = room_nights / available_room_nights
- 平均房价 ADR (Average Daily Rate) = room_revenue / room_nights
- 每可售间夜收入 RevPAR (Revenue per Available Room) = room_revenue / available_room_nights
- 渠道成本率 CCR (Channel Cost Ratio) = (channel_commission + marketing_subsidy) / room_revenue
- 净收益 NR (Net Revenue) = room_revenue - channel_commission - marketing_subsidy - variable_cost
- 净收益率 NM (Net Margin) = 净收益 / room_revenue

- RevPAR = ADR * 入住率

### A公司策略联动（Notebook补充）

- 价格调整比例 Price Adj% = (recommended_adr - adr) / adr
- 预期调价后转化 expected_cvr_after_price = cvr * (1 + price_elasticity * price_adj_pct)
- 补贴后占比 Subsidy Ratio = recommended_marketing_subsidy / room_revenue
- 推荐库存间夜 Recommended Inventory Nights = available_inventory_nights * inventory_weight
- 回滚标记 Rollback Flag = rollback_by_cancel OR rollback_by_cvr

## B公司案例（OTA运营收益）

- 点击率 CTR (Click-Through Rate) = clicks / impressions
- 下单转化率 Order CVR = orders / clicks
- 核销率 VR (Verification Rate) = verified_orders / orders
- 渠道成本率 CCR (Channel Cost Ratio) = (commission_cost + subsidy_cost + other_cost) / gmv
- 净收益 NR (Net Revenue) = gmv - commission_cost - subsidy_cost - other_cost
- 净收益率 NM (Net Margin) = 净收益 / gmv

### B公司A/B策略仿真（Notebook补充）

- 补贴带来的转化提升 cvr_lift_from_subsidy = (subsidy_multiplier - 1) * 0.25
- 排序权重提升 rank_lift = (ranking_weight - 1) * 0.20
- 订单因子 Order Factor = clip(1 + cvr_lift_from_subsidy + rank_lift - channel_penalty, 0.70, 1.50)
- 预期订单 Expected Orders = orders * Order Factor
- 预期GMV Expected GMV = expected_orders * unit_price * (1 + price_adjust_pct)
- 预期补贴成本 Expected Subsidy Cost = subsidy_cost * subsidy_multiplier
- 预期净收益 Expected Net Revenue = expected_gmv - commission_cost - expected_subsidy_cost - other_cost
- 预期净收益率 Expected Net Margin = expected_net_revenue / expected_gmv
- 决策看板收入代理 Rev Proxy = mean(gmv) (按A/B组均值)

## A/B效果计算（分层加权）

- 层内差异 Delta_l = mean(Y_B,l) - mean(Y_A,l)
- 总体差异 Delta = sum(w_l * Delta_l)
- 建议权重 w_l = n_l / sum(n_l)

### A/B决策护栏（Notebook补充）

- Go条件示例：
	- B组 NM >= A组 NM
	- B组 cancel_rate <= A组 cancel_rate + 0.01
	- B组 complaint_rate <= A组 complaint_rate + 0.002

