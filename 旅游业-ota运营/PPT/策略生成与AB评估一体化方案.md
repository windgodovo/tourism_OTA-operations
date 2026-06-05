<style>
@page { margin: 12mm 10mm; }
body { font-size: 18px; line-height: 1.4; }
h1, h2, h3 { page-break-after: avoid; margin: 0.5em 0 0.35em; }
p, li { orphans: 2; widows: 2; }
pre, table, blockquote { page-break-inside: avoid; }
pre, code { white-space: pre-wrap; word-break: break-word; }
table { font-size: 18px; }
hr { border: 0; border-top: 1px solid #d9d9d9; margin: 12px 0; }
</style>

# 策略生成 + A/B评估一体化方案（面试可投递版）

## 1. 项目目标
- 目标：构建“策略定义 + 效果评估 + 风险约束 + 扩量决策”一体化流水线。
- 适用：OTA运营、收益优化、定价策略、渠道增长分析岗位。
- 交付：可复现代码、可解释字段、可执行策略表、可口播方案。

---

## 2. 方法总览
1. 读取业务明细并构建KPI特征。
2. 做需求分层和渠道分层，控制样本结构差异。
3. 定义新旧策略参数（A控制组 / B实验组）。
4. 计算策略后指标，生成分层加权效果。
5. 通过主指标+护栏指标给出Go/No-Go。
6. 输出策略结果表并支持灰度扩量。

---

## 3. A/B策略定义
- A组（旧策略）
  - subsidy_multiplier = 1.00
  - ranking_weight = 1.00
  - channel_penalty = 0.00
  - price_adjust_pct = 0.00
- B组（新策略）
  - 高价值渠道：subsidy_multiplier上调、ranking_weight上调
  - 低净利渠道：channel_penalty提高
  - 热门时段：price_adjust_pct上调

参数以保守灰度起步，避免一次性放大风险。

---

## 4. 分层与分组口径
- 分层字段：city_tier + base_cvr_bucket
- 分层键：stratum = city_tier + "_" + base_cvr_bucket
- 分组规则：hash(city + channel + campaign + stratum + exp_id) % 2
  - 0 -> B（新策略）
  - 1 -> A（旧策略）

该口径保证可复现与层内可比。

---

## 5. 策略作用模型
- expected_orders = orders * (1 + cvr_lift_from_subsidy + rank_lift - channel_penalty)
- expected_gmv = expected_orders * unit_price * (1 + price_adjust_pct)
- expected_subsidy_cost = subsidy_cost * subsidy_multiplier
- expected_net_margin = (expected_gmv - commission_cost - expected_subsidy_cost - other_cost) / expected_gmv

为保证可解释性，保留策略前后字段并支持参数调优。

---

## 6. 评估框架
- 主指标
  - net_margin（核心）
  - rev_proxy（GMV均值代理）
- 次指标
  - order_cvr、verify_rate、channel_cost_ratio
- 护栏指标
  - cancel_rate
  - complaint_rate

分层加权：先算每层delta_l，再按w_l = n_l / sum(n_l)加权汇总overall_delta。

---

## 7. Go / No-Go阈值
- Go条件
  - overall_delta(net_margin) >= 0
  - B组 cancel_rate <= A组 + 0.01
  - B组 complaint_rate <= A组 + 0.002
- No-Go条件
  - 任一护栏超阈值，继续灰度或回滚

---

## 8. 已落地增强点（A公司策略实现）
- 价格策略升级
  - 分档提价（hot_strong / hot / offpeak）
  - 两点法渠道弹性修正
  - 同城同房型市场价差护栏
  - 取消率+转化率双回滚标记
- 补贴策略升级
  - 分档补贴（按需求、渠道价值、弹性）
  - 价格回滚联动抑制补贴
  - 补贴占收入上限（行级封顶）
- 库存策略联动
  - 价格风险联动
  - 促销强度联动
  - 补贴风险联动



---

## 9. 对应产物
- A公司Notebook实现
  - [interview-pack/notebook/a公司的策略实现.ipynb](../notebook/a公司的策略实现.ipynb)
- B公司A/B系统脚本
  - [interview-pack/python/b_company_strategy_design.py](../python/b_company_strategy_design.py)
- 策略输出表
  - [interview-pack/output/A_company_strategy_plan_from_notebook.csv](../output/A_company_strategy_plan_from_notebook.csv)

---

## 10. 面试讲解模板（技术版60秒）
- 我先做需求与渠道分层，保证策略评估可比。
- 在A/B框架内显式定义策略参数，并映射到策略后指标。
- 价格、补贴、库存都加入风险护栏和回滚标记，避免单指标优化。
- 评估采用分层加权+护栏判定，最终输出可执行策略表支持灰度扩量。
