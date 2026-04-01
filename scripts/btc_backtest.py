#!/usr/bin/env python3
"""
BTC Technical Indicator Backtester
自我学习式信号验证框架
"""

import json
import argparse
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import sys

try:
    import requests
except ImportError:
    print("❌ 需要安装 requests: pip install requests")
    sys.exit(1)


class BTCCandleData:
    """获取Binance K线数据"""
    
    BASE_URL = "https://api.binance.com/api/v3/klines"
    
    @classmethod
    def fetch_klines(cls, symbol: str = "BTCUSDT", interval: str = "1h", 
                     limit: int = 1000, lookback_days: int = 90) -> List[Dict]:
        """获取K线数据"""
        end_time = int(datetime.now().timestamp() * 1000)
        start_time = int((datetime.now() - timedelta(days=lookback_days)).timestamp() * 1000)
        
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit
        }
        
        response = requests.get(cls.BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        
        klines = response.json()
        
        candles = []
        for k in klines:
            candles.append({
                "open_time": k[0],
                "open": float(k[1]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4]),
                "volume": float(k[5]),
                "close_time": k[6]
            })
        
        return candles


class TechnicalIndicators:
    """技术指标计算"""
    
    @staticmethod
    def sma(prices: List[float], period: int) -> List[float]:
        """简单移动平均"""
        if len(prices) < period:
            return []
        sma = []
        for i in range(period - 1, len(prices)):
            sma.append(sum(prices[i - period + 1:i + 1]) / period)
        return sma
    
    @staticmethod
    def rsi(prices: List[float], period: int = 14) -> List[float]:
        """RSI指标"""
        if len(prices) < period + 1:
            return []
        
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        
        rsi_values = [50.0]  # 初始值
        for i in range(period, len(deltas)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
            
            if avg_loss == 0:
                rsi_values.append(100)
            else:
                rs = avg_gain / avg_loss
                rsi_values.append(100 - (100 / (1 + rs)))
        
        return rsi_values
    
    @staticmethod
    def bollinger_bands(prices: List[float], period: int = 20, std_dev: int = 2) -> Tuple[List[float], List[float], List[float]]:
        """布林带 (中轨, 上轨, 下轨)"""
        if len(prices) < period:
            return [], [], []
        
        middle = TechnicalIndicators.sma(prices, period)
        upper = []
        lower = []
        
        for i in range(period - 1, len(prices)):
            slice_prices = prices[i - period + 1:i + 1]
            mean = sum(slice_prices) / period
            variance = sum((p - mean) ** 2 for p in slice_prices) / period
            std = variance ** 0.5
            upper.append(mean + std_dev * std)
            lower.append(mean - std_dev * std)
        
        return middle, upper, lower
    
    @staticmethod
    def macd(prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[List[float], List[float], List[float]]:
        """MACD (macd线, 信号线, 柱状图)"""
        if len(prices) < slow:
            return [], [], []
        
        ema_fast = TechnicalIndicators._ema(prices, fast)
        ema_slow = TechnicalIndicators._ema(prices, slow)
        
        # 对齐到同一长度
        offset = slow - fast
        macd_line = [ema_fast[i + offset] - ema_slow[i] for i in range(len(ema_slow))]
        signal_line = TechnicalIndicators._ema(macd_line, signal)
        
        # 柱状图
        histogram = []
        signal_offset = signal - 1
        if len(signal_line) > signal_offset:
            for i in range(signal_offset, len(signal_line)):
                histogram.append(macd_line[i - signal_offset + signal - 1] - signal_line[i])
        
        return macd_line, signal_line, histogram
    
    @staticmethod
    def _ema(prices: List[float], period: int) -> List[float]:
        """指数移动平均"""
        if len(prices) < period:
            return []
        
        multiplier = 2 / (period + 1)
        ema = [sum(prices[:period]) / period]
        
        for i in range(period, len(prices)):
            ema.append((prices[i] - ema[-1]) * multiplier + ema[-1])
        
        return ema


class SignalBacktester:
    """信号回测器"""
    
    def __init__(self, candles: List[Dict]):
        self.candles = candles
        self.closes = [c["close"] for c in candles]
        self.opens = [c["open"] for c in candles]
        self.highs = [c["high"] for c in candles]
        self.lows = [c["low"] for c in candles]
        self.indicators = TechnicalIndicators()
        
        # 预计算指标
        self.ma5 = self.indicators.sma(self.closes, 5)
        self.ma20 = self.indicators.sma(self.closes, 20)
        self.ma50 = self.indicators.sma(self.closes, 50)
        self.rsi = self.indicators.rsi(self.closes, 14)
        self.bb_middle, self.bb_upper, self.bb_lower = self.indicators.bollinger_bands(self.closes, 20, 2)
        self.macd_line, self.macd_signal, self.macd_hist = self.indicators.macd(self.closes, 12, 26, 9)
    
    def _get_future_return(self, idx: int, hours: int) -> float:
        """计算idx位置hours小时后的收益率"""
        if idx + hours >= len(self.closes):
            return 0.0
        return (self.closes[idx + hours] - self.closes[idx]) / self.closes[idx]
    
    def _evaluate_signal(self, signal_name: str, samples: List[Tuple[int, bool]], 
                        threshold: float, holding_hours: int) -> Dict:
        """评估信号"""
        if len(samples) < 30:
            return {"name": signal_name, "sample_size": len(samples), "win_rate": 0, 
                    "condition": f"{holding_hours}h {'涨' if '买入' in signal_name else '跌'}>{threshold*100}%", 
                    "evaluation": "❌ 样本不足"}
        
        wins = sum(1 for _, win in samples if win)
        win_rate = wins / len(samples)
        
        if win_rate < 0.40:
            eval_mark = "❌无效"
        elif win_rate < 0.50:
            eval_mark = "⚠️勉强可用"
        elif win_rate < 0.60:
            eval_mark = "✅一般"
        else:
            eval_mark = "✅✅有效"
        
        return {
            "name": signal_name,
            "sample_size": len(samples),
            "success_count": wins,
            "win_rate": win_rate,
            "condition": f"{holding_hours}h {'涨' if '买入' in signal_name else '跌'}>{threshold*100}%",
            "evaluation": eval_mark
        }
    
    def test_ma_bullish_crossover(self, holding_hours: int = 8, threshold: float = 0.005) -> Dict:
        """均线多头排列买入信号回测"""
        samples = []
        # MA5 > MA20 > MA50，需要对齐到MA50长度
        start_idx = 50  # MA50需要50个数据点
        
        for i in range(start_idx, len(self.closes) - holding_hours):
            # 获取对齐后的MA值
            ma5_idx = i - (50 - 5 + 1)  # 调整索引
            ma20_idx = i - (50 - 20 + 1)
            
            if ma5_idx < 5 or ma20_idx < 20:
                continue
            
            ma5_val = self.ma5[ma5_idx] if ma5_idx < len(self.ma5) else 0
            ma20_val = self.ma20[ma20_idx] if ma20_idx < len(self.ma20) else 0
            ma50_val = self.ma50[i - 50] if i >= 50 and (i - 50) < len(self.ma50) else 0
            
            if ma5_val > ma20_val > ma50_val:
                ret = self._get_future_return(i, holding_hours)
                samples.append((i, ret > threshold))
        
        return self._evaluate_signal("均线多头排列 买入信号", samples, threshold, holding_hours)
    
    def test_ma_bearish_crossover(self, holding_hours: int = 8, threshold: float = 0.005) -> Dict:
        """均线空头排列卖出信号回测"""
        samples = []
        start_idx = 50
        
        for i in range(start_idx, len(self.closes) - holding_hours):
            ma5_idx = i - (50 - 5 + 1)
            ma20_idx = i - (50 - 20 + 1)
            
            if ma5_idx < 5 or ma20_idx < 20:
                continue
            
            ma5_val = self.ma5[ma5_idx] if ma5_idx < len(self.ma5) else 0
            ma20_val = self.ma20[ma20_idx] if ma20_idx < len(self.ma20) else 0
            ma50_val = self.ma50[i - 50] if i >= 50 and (i - 50) < len(self.ma50) else 0
            
            if ma5_val < ma20_val < ma50_val:
                ret = self._get_future_return(i, holding_hours)
                samples.append((i, ret < -threshold))
        
        return self._evaluate_signal("均线空头排列 卖出信号", samples, threshold, holding_hours)
    
    def test_rsi_oversold(self, holding_hours: int = 4, threshold: float = 0.02) -> Dict:
        """RSI超卖买入信号"""
        samples = []
        
        for i in range(14, len(self.rsi) - holding_hours):
            if self.rsi[i] < 30:
                ret = self._get_future_return(i, holding_hours)
                samples.append((i, ret > threshold))
        
        return self._evaluate_signal("RSI<30 买入信号", samples, threshold, holding_hours)
    
    def test_rsi_overbought(self, holding_hours: int = 4, threshold: float = 0.02) -> Dict:
        """RSI超买卖出信号"""
        samples = []
        
        for i in range(14, len(self.rsi) - holding_hours):
            if self.rsi[i] > 70:
                ret = self._get_future_return(i, holding_hours)
                samples.append((i, ret < -threshold))
        
        return self._evaluate_signal("RSI>70 卖出信号", samples, threshold, holding_hours)
    
    def test_bollinger_lower(self, holding_hours: int = 4, threshold: float = 0.02) -> Dict:
        """布林下轨触及买入"""
        samples = []
        
        for i in range(20, len(self.closes) - holding_hours):
            bb_idx = i - 20
            if bb_idx < len(self.bb_lower) and self.closes[i] <= self.bb_lower[bb_idx]:
                ret = self._get_future_return(i, holding_hours)
                samples.append((i, ret > threshold))
        
        return self._evaluate_signal("布林下轨触及 买入信号", samples, threshold, holding_hours)
    
    def test_macd_bullish_cross(self, holding_hours: int = 4, threshold: float = 0.01) -> Dict:
        """MACD金叉买入"""
        samples = []
        
        min_len = min(len(self.macd_line), len(self.macd_signal))
        for i in range(1, min_len - holding_hours):
            # macd从信号线下方穿越上方
            if self.macd_line[i-1] < self.macd_signal[i-1] and self.macd_line[i] > self.macd_signal[i]:
                # 对齐到closes索引
                closes_idx = i + (len(self.closes) - len(self.macd_line))
                if closes_idx + holding_hours < len(self.closes):
                    ret = self._get_future_return(closes_idx, holding_hours)
                    samples.append((i, ret > threshold))
        
        return self._evaluate_signal("MACD金叉 买入信号", samples, threshold, holding_hours)
    
    def test_macd_bearish_cross(self, holding_hours: int = 4, threshold: float = 0.01) -> Dict:
        """MACD死叉卖出"""
        samples = []
        
        min_len = min(len(self.macd_line), len(self.macd_signal))
        for i in range(1, min_len - holding_hours):
            if self.macd_line[i-1] > self.macd_signal[i-1] and self.macd_line[i] < self.macd_signal[i]:
                closes_idx = i + (len(self.closes) - len(self.macd_line))
                if closes_idx + holding_hours < len(self.closes):
                    ret = self._get_future_return(closes_idx, holding_hours)
                    samples.append((i, ret < -threshold))
        
        return self._evaluate_signal("MACD死叉 卖出信号", samples, threshold, holding_hours)
    
    def run_all_tests(self) -> List[Dict]:
        """运行所有回测"""
        results = [
            self.test_ma_bullish_crossover(),
            self.test_ma_bearish_crossover(),
            self.test_rsi_oversold(),
            self.test_rsi_overbought(),
            self.test_bollinger_lower(),
            self.test_macd_bullish_cross(),
            self.test_macd_bearish_cross(),
        ]
        return [r for r in results if r["sample_size"] > 0]


def generate_report(results: List[Dict], interval: str, lookback_days: int) -> str:
    """生成回测报告"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    table_rows = []
    for r in results:
        success_count = r.get('success_count', 0)
        table_rows.append(
            f"| {r['name']} | {r['sample_size']} | {success_count} | "
            f"{r['win_rate']*100:.1f}% | {r['condition']} | {r['evaluation']} |"
        )
    
    report = f"""---
## 📊 BTC技术指标回测报告
**生成时间**: {timestamp}
**数据范围**: 近{lookback_days}天 / {interval} K线

### 信号回测结果

| 信号 | 样本量 | 成功次数 | 胜率 | 条件 | 评估 |
|------|--------|----------|------|------|------|
{chr(10).join(table_rows)}

### 指标说明
- **RSI<30 / >70**: 经典超买超卖，4h后涨/跌2%为成功
- **MACD金叉/死叉**: MACD穿越信号线，4h后涨/跌1%为成功
- **布林下轨触及**: 价格触碰布林下轨，4h后涨超2%为成功
- **均线多头/空头排列**: MA5>MA20>MA50 或 MA5<MA20<MA50，8h后涨/跌0.5%为成功

### 数据来源
Binance API 近{lookback_days}天{interval} K线

---
"""
    return report


def main():
    parser = argparse.ArgumentParser(description="BTC Signal Backtester")
    parser.add_argument("--interval", "-i", default="1h", help="K线周期: 1h, 4h, 1d")
    parser.add_argument("--lookback", "-l", type=int, default=90, help="回看天数")
    parser.add_argument("--symbol", "-s", default="BTCUSDT", help="交易对")
    parser.add_argument("--signals", default="all", help="信号类型: all, ma, rsi, bb, macd")
    parser.add_argument("--update", action="store_true", help="增量更新模式")
    
    args = parser.parse_args()
    
    print(f"📡 获取BTC数据 ({args.interval}, 近{args.lookback}天)...")
    try:
        candles = BTCCandleData.fetch_klines(
            symbol=args.symbol,
            interval=args.interval,
            lookback_days=args.lookback
        )
        print(f"✅ 获取到 {len(candles)} 根K线")
    except Exception as e:
        print(f"❌ 获取数据失败: {e}")
        sys.exit(1)
    
    print("🔧 计算技术指标...")
    backtester = SignalBacktester(candles)
    
    print("📊 运行回测...")
    results = backtester.run_all_tests()
    
    print("\n" + "="*60)
    print("📊 回测结果")
    print("="*60)
    
    for r in results:
        print(f"\n{r['name']}:")
        print(f"  样本量: {r['sample_size']}")
        print(f"  胜率: {r['win_rate']*100:.1f}%")
        print(f"  评估: {r['evaluation']}")
    
    # 生成报告
    report = generate_report(results, args.interval, args.lookback)
    
    # 保存报告
    import os
    report_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reports")
    os.makedirs(report_dir, exist_ok=True)
    
    from datetime import date
    report_file = os.path.join(report_dir, f"btc_backtest_{date.today()}.md")
    
    with open(report_file, "w") as f:
        f.write(report)
    
    print(f"\n📄 报告已保存: {report_file}")


if __name__ == "__main__":
    main()
