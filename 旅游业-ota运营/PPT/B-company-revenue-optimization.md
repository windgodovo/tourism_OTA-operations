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

# B 公司案例
## OTA 运营 · 数据分析向 Revenue Optimization

> 漏斗诊断 → A/B 实验设计 → 策略仿真 → 分层加权评估 完整链路

---

## 业务背景

**核心矛盾**：订单增长 ≠ 净收益增长

- OTA 电商运营中，收益管理岗位少但决策权重高
- 渠道补贴与佣金成本侵蚀了表面增长的利润

**目标**：提升**渠道效率**与**收益质量**，而非单量最大化

---

## 问题拆解

**完整运营漏斗**：

```
曝光 (Impressions)
  → 点击 (Clicks / CTR)
    → 转化下单 (Orders / CVR)
      → 核销确认 (Verified / VR)
        → 取消 (Cancel Rate) ← 风险护栏
```

同时评估：**渠道佣金成本** + **活动补贴成本** → 得到真实 **net_margin**

---

## 数据体系

**多源汇总**：酒店 · 门票 · 客流 · 二销

**统一口径维度**：渠道 × 城市 × 活动

**日报 / 周报自动化**：
- 异常阈值自动告警（取消率、投诉率）
- 按城市分层、渠道分组可钻取

---

## 分析方法

**KPI 体系**：

| 指标 | 含义 |
|------|------|
| CTR | 点击率 |
| Order CVR | 转化率 |
| Verify Rate | 核销率 |
| Channel Cost Ratio | 渠道成本占比 |
| **Net Margin** | **核心收益率** |

**分层**：`city_tier` × `base_cvr_bucket`（qcut 三分位）

**加权**：`overall_delta = Σ (w_l × delta_l)`

---

## 策略方案设计

| 参数 | A 组（控制基线） | B 组（新策略） |
|------|----------------|---------------|
| subsidy_multiplier | 1.00 | 高价值渠道上调 |
| ranking_weight | 1.00 | 高价值渠道上调 |
| channel_penalty | 0.00 | 低净利渠道提高 |
| price_adjust_pct | 0.00 | 热门时段上调 |

通过**策略仿真**得到预测指标：expected_orders · expected_gmv · expected_net_margin

---

## A/B 实验设计

**分层**：`stratum = city_tier + "_" + city_base_cvr_bucket`

**层内随机分组**：
```
hash(city + channel + campaign + stratum + exp_id) % 2
  → 0 = B 组（实验）
  → 1 = A 组（控制）
```

**质量保障**：
- 每层必须 A/B 同时存在，否则该层跳过
- 同 exp_id 结果稳定可复现

---

## 评估指标与判定

| 类型 | 指标 | 阈值 |
|------|------|------|
| **主指标** | net_margin | B ≥ A |
| **主指标** | rev_proxy | GMV 均值代理 |
| **护栏** | cancel_rate | ≤ A + 0.01 |
| **护栏** | complaint_rate | ≤ A + 0.002 |

✅ 全部满足 → **建议扩量** ｜ ❌ 任一超阈值 → **灰度 / 回滚**

---

## 结果产出

- **分层效果表**：每层 delta_l 与权重 w_l 明细
- **A/B 决策看板**：rev_proxy / net_margin / cancel_rate / complaint_rate 对比
- **扩量建议**：自动生成"建议扩量 / 继续灰度 / 回滚"结论

---

## 组织协同价值

**痛点**：数据分析、运营、产品三方对"结果"解读不一致

**解法**：共用同一套口径字段 + 统一决策阈值 + 统一看板

**标准流程沉淀**：
```
分层 → 策略定义 → 仿真评估 → 护栏校验 → 扩量
```

---

## 总结 & 预设 Q&A

**我的优势**：数据分析 + 策略落地 + 复盘迭代

| 预设问题 | 核心答点 |
|----------|----------|
| 为什么分层？ | 控制城市结构与渠道结构差异，避免辛普森悖论 |
| 如何防实验污染？ | 哈希分组 + stratum + exp_id 三层保障 |
| 何时决定扩量？ | 主指标达标 **且** 护栏全部通过 |
