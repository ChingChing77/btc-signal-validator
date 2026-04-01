---
name: btc-signal-validator
description: BTC行情预测与验证自我学习框架 - 集成预测分析、信号验证、持续学习的完整闭环系统。用于BTC价格预测、信号回测验证、自学习优化策略。
metadata: {"openclaw":{"emoji":"📊","always":false,"requires":{"bins":["python3","curl","jq"],"modules":["pandas","numpy","requests","torch"]}}}
---

# BTC Signal Validator 📊

## 🚀 核心定位

**BTC行情预测与验证自我学习框架** — 集成预测分析、信号验证、持续学习的完整闭环系统。

```
┌─────────────────────────────────────────────────────────────┐
│                    自我学习闭环系统                           │
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐            │
│  │ 行情预测  │ -> │ 信号验证  │ -> │ 自我学习  │            │
│  │ Analysis │    │ Validate │    │  Learning │            │
│  └──────────┘    └──────────┘    └──────────┘            │
│       ↑                                   │                │
│       └──────────── 结果反馈 ◄────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

## 📋 功能模块

### 1. 行情预测 (Analysis)

**目的**: 基于多维度技术指标生成BTC价格预测信号

**预测方法**:

| 方法 | 描述 | 适用场景 |
|------|------|---------|
| 技术指标综合信号 | MA、RSI、MACD、布林带组合 | 短期波动 |
| 趋势跟踪 | 基于均线交叉判断方向 | 中期趋势 |
| 超买超卖 | RSI极端值预警 | 逆势反转 |
| 支撑阻力 | 价格触及关键位后的反应 | 区间震荡 |

**输出**: 预测信号 (买入/卖出/观望) + 置信度 + 目标位

### 2. 信号验证 (Validation)

**目的**: 用历史数据验证预测信号的准确率

**验证指标**:

- 胜率 (Win Rate)
- 盈亏比 (Profit Factor)
- 最大回撤 (Max Drawdown)
- 夏普比率 (Sharpe Ratio)

**验证流程**:

```
历史K线 -> 信号识别 -> 信号发生时记录预测 -> N小时后验证结果 -> 统计胜率
```

### 3. 自我学习 (Learning)

**目的**: 从预测结果中学习，持续优化策略

**学习机制**:

1. **结果收集** — 记录每次预测 + 实际结果
2. **特征分析** — 哪些信号在什么市场环境下有效
3. **权重调整** — 调整各指标的权重
4. **环境识别** — 牛市/熊市/震荡市采用不同策略
5. **迭代优化** — 定期重新训练参数

## 🎯 预测信号体系

### 信号级别

| 级别 | 名称 | 描述 | 置信度 |
|------|------|------|--------|
| 🟢 强烈买入 | STRONG_BUY | 多个指标共振看涨 | >70% |
| 🟢 买入 | BUY | 部分指标看涨 | 50-70% |
| 🟡 观望 | NEUTRAL | 多空力量均衡 | 40-50% |
| 🔴 卖出 | SELL | 部分指标看跌 | 30-40% |
| 🔴 强烈卖出 | STRONG_SELL | 多个指标共振看跌 | <30% |

### 指标权重 (初始值)

```yaml
weights:
  trend_ma: 0.25        # 均线趋势
  momentum_rsi: 0.20     # RSI动量
  volatility_bb: 0.15    # 布林带波动
  trend_macd: 0.20       # MACD趋势
  volume: 0.10          # 成交量确认
  support_resistance: 0.10  # 支撑阻力
```

## 📊 验证与学习流程

### 完整循环

```
1. 获取实时行情数据
2. 计算技术指标
3. 生成综合预测信号
4. 记录预测结果到历史数据库
5. 验证历史预测的准确率
6. 分析失败案例，找出原因
7. 调整指标权重
8. 下次预测时使用优化后的权重
```

### 学习结果评估

| 指标 | 优秀 | 良好 | 一般 | 需改进 |
|------|------|------|------|--------|
| 胜率 | >55% | 50-55% | 45-50% | <45% |
| 盈亏比 | >1.5 | 1.2-1.5 | 1.0-1.2 | <1.0 |
| 置信度校准 | >85% | 75-85% | 60-75% | <60% |

## 🛠️ 使用方法

### 快速预测

```bash
cd ~/.openclaw/workspace/skills/btc-signal-validator/scripts
python3 btc_predict.py --action predict
```

### 回测验证

```bash
python3 btc_predict.py --action backtest --lookback 90
```

### 自我学习

```bash
python3 btc_predict.py --action learn --iterations 10
```

### 完整闭环 (预测 -> 验证 -> 学习)

```bash
python3 btc_predict.py --action full
```

### 查看历史记录

```bash
python3 btc_predict.py --action history --days 30
```

## 📁 数据存储

```
skills/btc-signal-validator/
├── history/
│   ├── predictions_YYYY-MM-DD.json   # 每日预测记录
│   ├── validation_results.json         # 验证结果
│   └── learning_state.json            # 学习状态(权重等)
├── reports/
│   └── btc_analysis_YYYY-MM-DD.md    # 分析报告
└── data/
    └── btc_cache.json                 # 缓存数据
```

## ⚙️ 配置文件

`references/config.yaml`:

```yaml
# 预测参数
prediction:
  intervals: [1h, 4h, 1d]
  lookback_days: 90
  min_confidence: 0.40

# 验证参数
validation:
  min_samples: 30
  success_threshold:
    strong_buy: 0.03   # 3%
    buy: 0.015         # 1.5%
    hold: 0.005        # 0.5%
    sell: -0.015       # -1.5%
    strong_sell: -0.03 # -3%

# 学习参数
learning:
  enabled: true
  min_winrate_to_keep: 0.40
  decay_factor: 0.95
  learning_rate: 0.01
  max_weight_change: 0.05

# 指标权重 (可通过学习调整)
weights:
  trend_ma: 0.25
  momentum_rsi: 0.20
  volatility_bb: 0.15
  trend_macd: 0.20
  volume: 0.10
  support_resistance: 0.10
```

## 🔬 依赖

- Python 3.8+
- pandas, numpy, requests
- torch (用于Kronos预测模型)
- scikit-learn (用于统计分析)

## ⚠️ 免责声明

1. 本工具仅供学习研究，不构成投资建议
2. 历史表现不代表未来收益
3. 加密货币市场风险极高，请谨慎决策
4. 预测结果仅供参考，决策前请独立判断

---

**版本**: 2.0 (自我学习版)
**更新**: 2026-04-01
**作者**: ChingChing77
