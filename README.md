# BTC Signal Validator 📊

> BTC行情预测与验证自我学习框架 - 集成预测分析、信号验证、持续学习的完整闭环系统

## 🚀 快速开始

### 安装依赖

```bash
pip install pandas numpy requests torch scikit-learn
```

### 使用方法

```bash
# 行情预测
python3 scripts/btc_predict.py --action predict

# 回测验证
python3 scripts/btc_predict.py --action backtest --lookback 90

# 自我学习优化
python3 scripts/btc_predict.py --action learn

# 完整闭环 (预测+验证+学习)
python3 scripts/btc_predict.py --action full
```

## 📁 目录结构

```
btc-signal-validator/
├── SKILL.md                    # OpenClaw Skill 文档
├── README.md                   # 本文件
├── _meta.json                  # 元数据
├── references/
│   └── config.yaml            # 配置文件
├── scripts/
│   ├── btc_predict.py         # 主程序 (预测/验证/学习)
│   └── btc_backtest.py        # 传统回测脚本
├── history/                    # 历史预测数据
└── reports/                    # 回测报告
```

## 🔄 自我学习闭环

```
┌──────────┐    ┌──────────┐    ┌──────────┐
│ 行情预测  │ -> │ 信号验证  │ -> │ 自我学习  │
│ Analysis │    │Validate │    │ Learning │
└──────────┘    └──────────┘    └──────────┘
     ↑                              │
     └─────────── 结果反馈 ◄─────────┘
```

## 📊 信号体系

| 信号 | 置信度 | 描述 |
|------|--------|------|
| 🟢💚 STRONG_BUY | >65% | 强烈买入 |
| 🟢 BUY | 55-65% | 买入 |
| 🟡 NEUTRAL | 45-55% | 观望 |
| 🔴 SELL | 35-45% | 卖出 |
| 🔴💔 STRONG_SELL | <35% | 强烈卖出 |

## ⚙️ 技术指标

- **MA均线趋势** (25%) - 多头/空头排列
- **RSI动量** (20%) - 超买超卖
- **MACD趋势** (20%) - 金叉死叉
- **布林带波动** (15%) - 触及上下轨
- **成交量确认** (10%) - 放量缩量
- **支撑阻力** (10%) - 区间位置

## 📈 验证指标

- **胜率** - 预测成功率
- **盈亏比** - 平均盈利/平均亏损
- **置信度校准** - 预测置信度与实际符合度

## ⚠️ 免责声明

本工具仅供学习研究，不构成投资建议。加密货币市场风险极高，请谨慎决策。

---

**Author**: ChingChing77  
**License**: MIT
