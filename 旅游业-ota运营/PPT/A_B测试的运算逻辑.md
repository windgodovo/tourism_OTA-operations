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

# A/B 测试运算逻辑
## 与当前实现对齐版

> 核心思想：**先分层，再层内随机** — 两步叠加才是"分层随机"

---

## 为什么需要分层随机？

**普通随机的问题**：
- 一线城市 vs 下沉城市，基线转化率差异极大
- 直接比较 A/B 均值，结论会被城市结构污染

**分层随机的收益**：
- 每层内部 A/B 可比
- 加权汇总时消除结构性偏差
- 避免**辛普森悖论**误导决策

---

## 两步法全流程

```
Step 1：分层（Stratify）
  → city_tier × base_cvr_bucket 生成 stratum

Step 2：层内哈希分组（Hash Randomization）
  → hash(city + channel + campaign + stratum + exp_id)
  → 偶数 → B 组（实验） ｜ 奇数 → A 组（控制）

Step 3：层内效果计算
  → delta_l = mean_B_l − mean_A_l

Step 4：加权汇总
  → overall_delta = Σ (w_l × delta_l)
    w_l = n_l / Σ n_l
```

---

## 1. 目标
- 在可比样本上评估新旧策略差异，避免结构偏差导致误判。

---

## 2. 两步法
1. 先分层（Stratify）
2. 再层内哈希分组（Hash Randomization）

两步叠加才是“分层随机”。

---

## 3. 分层口径（当前脚本）
```python
# 先算城市基线转化
city_base = df.groupby("city", as_index=False)["order_cvr"].mean()
city_base = city_base.rename(columns={"order_cvr": "city_base_cvr"})
df = df.merge(city_base, on="city", how="left")

# 基线转化按分位分桶
df["base_cvr_bucket"] = pd.qcut(
    df["city_base_cvr"],
    q=3,
    duplicates="drop",
).astype(str)

# 分层键
df["stratum"] = df["city_tier"].astype(str) + "_" + df["base_cvr_bucket"]
```

---

## 4. 层内哈希分组（当前脚本）
```python
import hashlib

def assign_group(city: str, channel: str, campaign: str, stratum: str, exp_id: str) -> str:
    entity = f"{city}_{channel}_{campaign}"
    key = f"{entity}_{stratum}_{exp_id}"
    h = int(hashlib.md5(key.encode()).hexdigest(), 16)
    return "B" if h % 2 == 0 else "A"
```

说明：
- 当前实现使用 city + channel + campaign + stratum + exp_id 作为分组主键。
- 同一 exp_id 下可复现；更换 exp_id 可得到新一轮分组。

---

## 5. 分层加权评估
每层计算：
- mean_A
- mean_B
- delta_l = mean_B - mean_A

总体效果：
- w_l = n_l / sum(n_l)
- overall_delta = sum(w_l * delta_l)

该方法降低了城市结构与渠道结构差异造成的偏差风险。

---

## 6. 实操提示
- 分层粒度不要过细，避免层内样本不足。
- 若某层缺A或缺B样本，该层不参与加权汇总。
- 建议统一维护 exp_id 命名规范，便于复盘追踪。