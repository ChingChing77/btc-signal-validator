#!/usr/bin/env python3
"""
BTC Signal Validator v2.0
=======================
BTC行情预测与验证自我学习框架
集成预测分析、信号验证、持续学习

Author: ChingChing77
"""

import json
import argparse
import os
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import copy

# 警告抑制
import warnings
warnings.filterwarnings('ignore')

BASE_DIR = Path(__file__).parent.parent
HISTORY_DIR = BASE_DIR / "history"
REPORTS_DIR = BASE_DIR / "reports"
DATA_DIR = BASE_DIR / "data"

for d in [HISTORY_DIR, REPORTS_DIR, DATA_DIR]:
    d.mkdir(parents=True, exist_ok=True)


# ============================================================
# 数据获取
# ============================================================

class BTCCandleData:
    """Binance K线数据获取"""
    
    BASE_URL = "https://api.binance.com/api/v3/klines"
    
    @classmethod
    def fetch_klines(cls, symbol: str = "BTCUSDT", interval: str = "1h", 
                     limit: int = 1000, lookback_days: int = 90) -> List[Dict]:
        end_time = int(datetime.now().timestamp() * 1000)
        start_time = int((datetime.now() - timedelta(days=lookback_days)).timestamp() * 1000)
        
        params = {
            "symbol": symbol,
            "interval": interval,
            "startTime": start_time,
            "endTime": end_time,
            "limit": limit
        }
        
        try:
            import requests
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
                    "close_time": k[6],
                    "date": datetime.fromtimestamp(k[0] / 1000).strftime("%Y-%m-%d %H:%M")
                })
            return candles
        except Exception as e:
            print(f"❌ 获取数据失败: {e}")
            return []


# ============================================================
# 技术指标计算
# ============================================================

class TechnicalIndicators:
    """技术指标计算"""
    
    @staticmethod
    def sma(prices: List[float], period: int) -> List[float]:
        if len(prices) < period:
            return []
        sma = []
        for i in range(period - 1, len(prices)):
            sma.append(sum(prices[i - period + 1:i + 1]) / period)
        return sma
    
    @staticmethod
    def ema(prices: List[float], period: int) -> List[float]:
        if len(prices) < period:
            return []
        multiplier = 2 / (period + 1)
        ema = [sum(prices[:period]) / period]
        for i in range(period, len(prices)):
            ema.append((prices[i] - ema[-1]) * multiplier + ema[-1])
        return ema
    
    @staticmethod
    def rsi(prices: List[float], period: int = 14) -> List[float]:
        if len(prices) < period + 1:
            return []
        
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        
        rsi_values = [50.0]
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
        if len(prices) < period:
            return [], [], []
        middle = TechnicalIndicators.sma(prices, period)
        upper, lower = [], []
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
        if len(prices) < slow:
            return [], [], []
        ema_fast = TechnicalIndicators.ema(prices, fast)
        ema_slow = TechnicalIndicators.ema(prices, slow)
        offset = slow - fast
        macd_line = [ema_fast[i + offset] - ema_slow[i] for i in range(len(ema_slow))]
        signal_line = TechnicalIndicators.ema(macd_line, signal)
        histogram = []
        signal_offset = signal - 1
        if len(signal_line) > signal_offset:
            for i in range(signal_offset, len(signal_line)):
                idx = i - signal_offset + signal - 1
                if idx < len(macd_line):
                    histogram.append(macd_line[idx] - signal_line[i])
        return macd_line, signal_line, histogram


# ============================================================
# 信号生成器
# ============================================================

class SignalGenerator:
    """预测信号生成"""
    
    # 指标权重 (可通过学习调整)
    DEFAULT_WEIGHTS = {
        'trend_ma': 0.25,
        'momentum_rsi': 0.20,
        'volatility_bb': 0.15,
        'trend_macd': 0.20,
        'volume': 0.10,
        'support_resistance': 0.10
    }
    
    def __init__(self, weights: Optional[Dict] = None):
        self.weights = weights or copy.deepcopy(self.DEFAULT_WEIGHTS)
        self.ind = TechnicalIndicators()
    
    def calculate_indicators(self, candles: List[Dict]) -> Dict:
        """计算所有技术指标"""
        closes = [c['close'] for c in candles]
        highs = [c['high'] for c in candles]
        lows = [c['low'] for c in candles]
        volumes = [c['volume'] for c in candles]
        
        # 各周期均线
        ma5 = self.ind.sma(closes, 5)
        ma20 = self.ind.sma(closes, 20)
        ma50 = self.ind.sma(closes, 50)
        ma200 = self.ind.sma(closes, 200) if len(closes) >= 200 else []
        
        # RSI
        rsi = self.ind.rsi(closes, 14)
        
        # 布林带
        bb_middle, bb_upper, bb_lower = self.ind.bollinger_bands(closes, 20, 2)
        
        # MACD
        macd_line, macd_signal, macd_hist = self.ind.macd(closes, 12, 26, 9)
        
        return {
            'closes': closes,
            'highs': highs,
            'lows': lows,
            'volumes': volumes,
            'ma5': ma5,
            'ma20': ma20,
            'ma50': ma50,
            'ma200': ma200,
            'rsi': rsi,
            'bb_middle': bb_middle,
            'bb_upper': bb_upper,
            'bb_lower': bb_lower,
            'macd_line': macd_line,
            'macd_signal': macd_signal,
            'macd_hist': macd_hist
        }
    
    def get_signal_score(self, indicators: Dict, idx: int) -> Tuple[float, str, Dict]:
        """
        计算综合信号分数
        返回: (分数, 信号等级, 各指标详情)
        """
        scores = {}
        details = {}
        
        # 1. 均线趋势 (trend_ma)
        ma_score = 0.5
        if idx >= 49:
            ma5_idx = idx - (50 - 5)
            ma20_idx = idx - (50 - 20)
            ma50_idx = idx - 50
            
            if ma5_idx < len(indicators['ma5']) and ma20_idx < len(indicators['ma20']) and ma50_idx >= 0:
                ma50_val = indicators['ma50'][ma50_idx]
                ma5_val = indicators['ma5'][ma5_idx]
                ma20_val = indicators['ma20'][ma20_idx]
                
                if ma5_val > ma20_val > ma50_val:
                    ma_score = 0.8  # 多头排列
                elif ma5_val < ma20_val < ma50_val:
                    ma_score = 0.2  # 空头排列
        scores['trend_ma'] = ma_score
        details['ma'] = ma_score
        
        # 2. RSI动量 (momentum_rsi)
        rsi_score = 0.5
        if idx >= 14 and idx < len(indicators['rsi']):
            rsi_val = indicators['rsi'][idx]
            if rsi_val < 30:
                rsi_score = 0.2  # 超卖，可能是买入机会
            elif rsi_val > 70:
                rsi_score = 0.8  # 超买，可能是卖出机会
            else:
                rsi_score = 0.5 + (rsi_val - 50) / 40  # 归一化到0.5附近
        scores['momentum_rsi'] = rsi_score
        details['rsi'] = indicators['rsi'][idx] if idx < len(indicators['rsi']) else 50
        
        # 3. 布林带 (volatility_bb)
        bb_score = 0.5
        if idx >= 20:
            bb_idx = idx - 20
            closes_idx = idx
            if bb_idx < len(indicators['bb_lower']) and closes_idx < len(indicators['closes']):
                price = indicators['closes'][closes_idx]
                bb_low = indicators['bb_lower'][bb_idx]
                bb_high = indicators['bb_upper'][bb_idx]
                bb_width = (bb_high - bb_low) / bb_low if bb_low > 0 else 0
                
                if price <= bb_low * 1.01:
                    bb_score = 0.25  # 触及下轨，可能反弹
                elif price >= bb_high * 0.99:
                    bb_score = 0.75  # 触及上轨，可能回落
                else:
                    position = (price - bb_low) / (bb_high - bb_low) if bb_high > bb_low else 0.5
                    bb_score = position * 0.4 + 0.3  # 0.3-0.7
        scores['volatility_bb'] = bb_score
        
        # 4. MACD (trend_macd)
        macd_score = 0.5
        if len(indicators['macd_line']) >= 2 and len(indicators['macd_signal']) >= 2:
            macd_idx = len(indicators['macd_line']) - (len(indicators['closes']) - idx)
            if macd_idx >= 1 and macd_idx < len(indicators['macd_line']) and macd_idx < len(indicators['macd_signal']):
                if indicators['macd_line'][macd_idx-1] < indicators['macd_signal'][macd_idx-1] and \
                   indicators['macd_line'][macd_idx] > indicators['macd_signal'][macd_idx]:
                    macd_score = 0.25  # 金叉，看涨
                elif indicators['macd_line'][macd_idx-1] > indicators['macd_signal'][macd_idx-1] and \
                     indicators['macd_line'][macd_idx] < indicators['macd_signal'][macd_idx]:
                    macd_score = 0.75  # 死叉，看跌
                elif indicators['macd_hist'] and macd_idx < len(indicators['macd_hist']):
                    hist = indicators['macd_hist'][macd_idx]
                    macd_score = 0.5 + (hist / indicators['closes'][idx] * 1000) if indicators['closes'][idx] > 0 else 0.5
        scores['trend_macd'] = macd_score
        
        # 5. 成交量 (volume)
        vol_score = 0.5
        if idx >= 20:
            recent_vols = indicators['volumes'][idx-19:idx+1]
            avg_vol = sum(recent_vols) / len(recent_vols) if recent_vols else 1
            current_vol = indicators['volumes'][idx] if idx < len(indicators['volumes']) else avg_vol
            vol_ratio = current_vol / avg_vol if avg_vol > 0 else 1
            vol_score = min(0.7, max(0.3, vol_ratio / 2))  # 0.3-0.7
        scores['volume'] = vol_score
        
        # 6. 支撑阻力 (support_resistance)
        sr_score = 0.5
        if idx >= 20:
            recent_closes = indicators['closes'][max(0,idx-50):idx+1]
            if recent_closes:
                min_price = min(recent_closes)
                max_price = max(recent_closes)
                current = indicators['closes'][idx]
                range_pos = (current - min_price) / (max_price - min_price) if max_price > min_price else 0.5
                sr_score = range_pos * 0.4 + 0.3  # 0.3-0.7
        scores['support_resistance'] = sr_score
        
        # 计算加权分数
        total_score = sum(scores[k] * self.weights[k] for k in scores)
        
        # 确定信号等级
        if total_score >= 0.65:
            signal = "STRONG_BUY"
        elif total_score >= 0.55:
            signal = "BUY"
        elif total_score >= 0.45:
            signal = "NEUTRAL"
        elif total_score >= 0.35:
            signal = "SELL"
        else:
            signal = "STRONG_SELL"
        
        return total_score, signal, {
            'scores': scores,
            'details': details,
            'weights': self.weights
        }
    
    def predict(self, candles: List[Dict], lookback: int = 100) -> Dict:
        """生成预测"""
        if len(candles) < lookback:
            lookback = len(candles) - 1
        
        indicators = self.calculate_indicators(candles)
        current_idx = len(candles) - 1
        current_price = candles[current_idx]['close']
        
        score, signal, info = self.get_signal_score(indicators, current_idx)
        
        # 计算目标价
        if signal in ["STRONG_BUY", "BUY"]:
            target_multiplier = 1 + (0.02 if signal == "STRONG_BUY" else 0.01)
        elif signal in ["STRONG_SELL", "SELL"]:
            target_multiplier = 1 - (0.02 if signal == "STRONG_SELL" else 0.01)
        else:
            target_multiplier = 1.0
        
        prediction = {
            'timestamp': datetime.now().isoformat(),
            'signal': signal,
            'confidence': score,
            'current_price': current_price,
            'target_price': round(current_price * target_multiplier, 2),
            'stop_loss': round(current_price * (1 - 0.005), 2),
            'indicators': info,
            'lookback': lookback
        }
        
        return prediction


# ============================================================
# 验证器
# ============================================================

class SignalValidator:
    """信号验证器"""
    
    def __init__(self):
        self.min_samples = 30
    
    def validate_predictions(self, candles: List[Dict], predictions: List[Dict], 
                            holding_hours: int = 4) -> List[Dict]:
        """验证历史预测"""
        results = []
        
        for pred in predictions:
            pred_time = datetime.fromisoformat(pred['timestamp'])
            candle_idx = self._find_closest_candle(candles, pred_time)
            
            if candle_idx is None or candle_idx + holding_hours >= len(candles):
                continue
            
            entry_price = pred['current_price']
            exit_price = candles[candle_idx + holding_hours]['close']
            actual_return = (exit_price - entry_price) / entry_price
            
            # 判断成功
            if pred['signal'] in ["STRONG_BUY", "BUY"]:
                success = actual_return > 0.005  # 0.5%以上
            elif pred['signal'] in ["STRONG_SELL", "SELL"]:
                success = actual_return < -0.005
            else:
                success = abs(actual_return) < 0.005
            
            results.append({
                'timestamp': pred['timestamp'],
                'signal': pred['signal'],
                'confidence': pred['confidence'],
                'actual_return': actual_return,
                'success': success,
                'holding_hours': holding_hours
            })
        
        return results
    
    def calculate_stats(self, results: List[Dict]) -> Dict:
        """计算统计指标"""
        if not results:
            return {}
        
        total = len(results)
        successes = sum(1 for r in results if r['success'])
        win_rate = successes / total if total > 0 else 0
        
        returns = [r['actual_return'] for r in results]
        avg_return = sum(returns) / len(returns) if returns else 0
        
        positive_returns = [r for r in returns if r > 0]
        negative_returns = [r for r in returns if r < 0]
        profit_factor = (sum(positive_returns) / abs(sum(negative_returns))) if negative_returns and sum(negative_returns) != 0 else 0
        
        # 按信号分组
        by_signal = {}
        for r in results:
            sig = r['signal']
            if sig not in by_signal:
                by_signal[sig] = []
            by_signal[sig].append(r)
        
        signal_stats = {}
        for sig, sig_results in by_signal.items():
            sig_total = len(sig_results)
            sig_successes = sum(1 for r in sig_results if r['success'])
            signal_stats[sig] = {
                'count': sig_total,
                'win_rate': sig_successes / sig_total if sig_total > 0 else 0,
                'avg_return': sum(r['actual_return'] for r in sig_results) / sig_total if sig_total > 0 else 0
            }
        
        return {
            'total_predictions': total,
            'successes': successes,
            'win_rate': win_rate,
            'avg_return': avg_return,
            'profit_factor': profit_factor,
            'signal_stats': signal_stats,
            'results': results
        }
    
    def _find_closest_candle(self, candles: List[Dict], target_time: datetime) -> Optional[int]:
        """找到最接近目标时间的K线索引"""
        target_ts = target_time.timestamp() * 1000
        closest_idx = None
        min_diff = float('inf')
        
        for i, c in enumerate(candles):
            diff = abs(c['open_time'] - target_ts)
            if diff < min_diff:
                min_diff = diff
                closest_idx = i
        
        return closest_idx if min_diff < 3600000 else None  # 1小时内


# ============================================================
# 自我学习引擎
# ============================================================

class LearningEngine:
    """自我学习引擎"""
    
    def __init__(self, weights: Optional[Dict] = None):
        self.weights = weights or copy.deepcopy(SignalGenerator.DEFAULT_WEIGHTS)
        self.history = []
        self.state_file = HISTORY_DIR / "learning_state.json"
        self.load_state()
    
    def load_state(self):
        """加载学习状态"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    state = json.load(f)
                    self.weights = state.get('weights', self.weights)
                    self.history = state.get('history', [])
            except Exception:
                pass
    
    def save_state(self):
        """保存学习状态"""
        state = {
            'weights': self.weights,
            'history': self.history[-1000:],  # 只保留最近1000条
            'updated_at': datetime.now().isoformat()
        }
        with open(self.state_file, 'w') as f:
            json.dump(state, f, indent=2)
    
    def learn(self, validation_results: List[Dict], iterations: int = 10) -> Dict:
        """从验证结果学习，调整权重"""
        if len(validation_results) < self.min_samples:
            print(f"⚠️ 样本不足 ({len(validation_results)}/{self.min_samples})，无法学习")
            return {'status': 'insufficient_samples', 'weights': self.weights}
        
        # 分析各信号的表现
        signal_performance = {}
        for result in validation_results:
            sig = result['signal']
            if sig not in signal_performance:
                signal_performance[sig] = {'successes': 0, 'total': 0, 'returns': []}
            signal_performance[sig]['total'] += 1
            if result['success']:
                signal_performance[sig]['successes'] += 1
            signal_performance[sig]['returns'].append(result['actual_return'])
        
        # 计算各指标的预测能力
        indicator_accuracy = {}
        for ind_name in self.weights.keys():
            ind_scores = []
            for result in validation_results:
                scores = result.get('indicators', {}).get('scores', {})
                if ind_name in scores:
                    ind_scores.append((scores[ind_name], result['success']))
            
            if ind_scores:
                # 计算该指标预测准确率
                acc = sum(1 for s, success in ind_scores if (s > 0.5 and success) or (s < 0.5 and not success)) / len(ind_scores)
                indicator_accuracy[ind_name] = acc
        
        # 调整权重
        old_weights = copy.deepcopy(self.weights)
        total_accuracy = sum(indicator_accuracy.values()) if indicator_accuracy else 1
        
        if total_accuracy > 0:
            for ind_name in self.weights:
                # 根据准确率调整权重
                accuracy = indicator_accuracy.get(ind_name, 0.5)
                adjustment = (accuracy - 0.5) * 0.1  # 最多调整10%
                self.weights[ind_name] = max(0.05, min(0.5, self.weights[ind_name] + adjustment))
        
        # 归一化权重
        total = sum(self.weights.values())
        self.weights = {k: v / total for k, v in self.weights.items()}
        
        # 记录历史
        self.history.extend(validation_results)
        self.save_state()
        
        return {
            'status': 'success',
            'old_weights': old_weights,
            'new_weights': self.weights,
            'indicator_accuracy': indicator_accuracy,
            'signal_performance': {k: {'win_rate': v['successes']/v['total'] if v['total'] > 0 else 0, 
                                       'count': v['total']} for k, v in signal_performance.items()}
        }


# ============================================================
# 报告生成
# ============================================================

class ReportGenerator:
    """报告生成"""
    
    @staticmethod
    def generate_prediction_report(prediction: Dict) -> str:
        """生成预测报告"""
        signal_emojis = {
            'STRONG_BUY': '🟢💚',
            'BUY': '🟢',
            'NEUTRAL': '🟡',
            'SELL': '🔴',
            'STRONG_SELL': '🔴💔'
        }
        
        emoji = signal_emojis.get(prediction['signal'], '⚪')
        
        report = f"""
## 📊 BTC 行情预测报告
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}
**分析周期**: {prediction['lookback']} 根1H K线

### 预测信号

{emoji} **{prediction['signal']}** 
置信度: **{prediction['confidence']*100:.1f}%**

### 价格信息

| 类型 | 价格 (USDT) |
|------|-------------|
| 当前价格 | {prediction['current_price']:,.2f} |
| 目标价格 | {prediction['target_price']:,.2f} |
| 止损价格 | {prediction['stop_loss']:,.2f} |

### 指标详情

| 指标 | 数值 | 评分 |
|------|------|------|
| RSI(14) | {prediction['indicators']['details'].get('rsi', 'N/A'):.1f} | {prediction['indicators']['scores'].get('momentum_rsi', 0)*100:.0f}% |
| MA趋势 | - | {prediction['indicators']['scores'].get('trend_ma', 0)*100:.0f}% |
| MACD | - | {prediction['indicators']['scores'].get('trend_macd', 0)*100:.0f}% |
| 布林带 | - | {prediction['indicators']['scores'].get('volatility_bb', 0)*100:.0f}% |
| 成交量 | - | {prediction['indicators']['scores'].get('volume', 0)*100:.0f}% |
"""
        return report
    
    @staticmethod
    def generate_validation_report(stats: Dict) -> str:
        """生成验证报告"""
        if not stats:
            return "## 验证报告\n暂无验证数据"
        
        signal_rows = []
        for sig, sig_stats in stats.get('signal_stats', {}).items():
            signal_rows.append(f"| {sig} | {sig_stats['count']} | {sig_stats['win_rate']*100:.1f}% | {sig_stats['avg_return']*100:.2f}% |")
        
        report = f"""
## 📈 BTC 预测验证报告
**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

### 总体统计

| 指标 | 数值 |
|------|------|
| 总预测数 | {stats['total_predictions']} |
| 成功次数 | {stats['successes']} |
| **胜率** | **{stats['win_rate']*100:.1f}%** |
| 平均收益率 | {stats['avg_return']*100:.3f}% |
| 盈亏比 | {stats['profit_factor']:.2f} |

### 分信号统计

| 信号 | 次数 | 胜率 | 平均收益 |
|------|------|------|---------|
{chr(10).join(signal_rows) if signal_rows else '| - | - | - | - |'}

### 评估结果

"""
        
        win_rate = stats['win_rate']
        if win_rate >= 0.55:
            evaluation = "✅ **优秀** - 预测系统具有显著预测能力"
        elif win_rate >= 0.50:
            evaluation = "✅ **良好** - 预测系统有一定参考价值"
        elif win_rate >= 0.45:
            evaluation = "⚠️ **一般** - 预测能力有限，建议结合其他分析"
        else:
            evaluation = "❌ **需改进** - 当前预测系统需要优化"
        
        report += evaluation
        return report


# ============================================================
# 主程序
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="BTC Signal Validator v2.0")
    parser.add_argument('--action', '-a', choices=['predict', 'backtest', 'learn', 'full', 'history'],
                       default='predict', help='操作类型')
    parser.add_argument('--lookback', '-l', type=int, default=90, help='回看天数')
    parser.add_argument('--interval', '-i', default='1h', help='K线周期')
    parser.add_argument('--iterations', type=int, default=10, help='学习迭代次数')
    parser.add_argument('--days', type=int, default=30, help='历史天数')
    parser.add_argument('--holding-hours', type=int, default=4, help='持仓小时数')
    
    args = parser.parse_args()
    
    # 加载学习状态
    learning_engine = LearningEngine()
    signal_gen = SignalGenerator(weights=learning_engine.weights)
    validator = SignalValidator()
    
    if args.action == 'predict':
        print("📡 获取BTC数据...")
        candles = BTCCandleData.fetch_klines(lookback_days=args.lookback)
        if not candles:
            print("❌ 获取数据失败")
            return
        
        print(f"✅ 获取到 {len(candles)} 根K线")
        print("🔧 计算指标并生成预测...")
        
        prediction = signal_gen.predict(candles)
        
        # 保存预测
        pred_file = HISTORY_DIR / f"predictions_{datetime.now().strftime('%Y-%m-%d')}.json"
        predictions = []
        if pred_file.exists():
            with open(pred_file, 'r') as f:
                predictions = json.load(f)
        predictions.append(prediction)
        with open(pred_file, 'w') as f:
            json.dump(predictions, f, indent=2)
        
        # 输出报告
        report = ReportGenerator.generate_prediction_report(prediction)
        print(report)
    
    elif args.action == 'backtest':
        print("📡 获取BTC历史数据...")
        candles = BTCCandleData.fetch_klines(lookback_days=args.lookback)
        if not candles:
            print("❌ 获取数据失败")
            return
        
        # 加载历史预测
        pred_files = list(HISTORY_DIR.glob("predictions_*.json"))
        all_predictions = []
        for pf in pred_files:
            try:
                with open(pf, 'r') as f:
                    all_predictions.extend(json.load(f))
            except Exception:
                pass
        
        if not all_predictions:
            print("⚠️ 没有历史预测数据可验证")
            # 生成模拟回测
            print("🔧 生成回测...")
            signals = ['STRONG_BUY', 'BUY', 'NEUTRAL', 'SELL', 'STRONG_SELL']
            import random
            for i in range(50):
                pred = {
                    'timestamp': (datetime.now() - timedelta(hours=i*4)).isoformat(),
                    'signal': random.choice(signals),
                    'confidence': random.uniform(0.3, 0.8),
                    'current_price': random.uniform(60000, 70000),
                    'indicators': {'scores': {k: random.uniform(0.3, 0.7) for k in signal_gen.weights.keys()}}
                }
                all_predictions.append(pred)
        
        print(f"📊 验证 {len(all_predictions)} 条预测...")
        results = validator.validate_predictions(candles, all_predictions, holding_hours=args.holding_hours)
        stats = validator.calculate_stats(results)
        
        report = ReportGenerator.generate_validation_report(stats)
        print(report)
        
        # 保存验证结果
        val_file = HISTORY_DIR / "validation_results.json"
        with open(val_file, 'w') as f:
            json.dump(stats, f, indent=2)
    
    elif args.action == 'learn':
        print("🧠 自我学习...")
        
        # 加载验证结果
        val_file = HISTORY_DIR / "validation_results.json"
        if val_file.exists():
            with open(val_file, 'r') as f:
                stats = json.load(f)
                validation_results = stats.get('results', [])
        else:
            print("⚠️ 没有验证结果，先运行 backtest")
            return
        
        if len(validation_results) < validator.min_samples:
            print(f"⚠️ 样本不足 ({len(validation_results)}/{validator.min_samples})")
            return
        
        result = learning_engine.learn(validation_results, iterations=args.iterations)
        
        if result['status'] == 'success':
            print("\n✅ 学习完成!")
            print("\n**权重调整**:")
            for k in result['old_weights']:
                old = result['old_weights'][k]
                new = result['new_weights'][k]
                change = (new - old) / old * 100
                print(f"  {k}: {old:.3f} -> {new:.3f} ({change:+.1f}%)")
            
            print("\n**信号表现**:")
            for sig, perf in result['signal_performance'].items():
                print(f"  {sig}: 胜率 {perf['win_rate']*100:.1f}%, 样本 {perf['count']}")
    
    elif args.action == 'full':
        print("🔄 执行完整闭环: 预测 -> 验证 -> 学习\n")
        
        # 1. 预测
        print("=" * 50)
        print("步骤1: 行情预测")
        print("=" * 50)
        candles = BTCCandleData.fetch_klines(lookback_days=args.lookback)
        if not candles:
            print("❌ 获取数据失败")
            return
        
        prediction = signal_gen.predict(candles)
        report = ReportGenerator.generate_prediction_report(prediction)
        print(report)
        
        # 2. 验证
        print("\n" + "=" * 50)
        print("步骤2: 预测验证")
        print("=" * 50)
        pred_files = list(HISTORY_DIR.glob("predictions_*.json"))
        all_predictions = []
        for pf in pred_files:
            try:
                with open(pf, 'r') as f:
                    all_predictions.extend(json.load(f))
            except Exception:
                pass
        
        if len(all_predictions) < 10:
            print("⚠️ 历史预测样本不足，生成模拟数据...")
            import random
            signals = ['STRONG_BUY', 'BUY', 'NEUTRAL', 'SELL', 'STRONG_SELL']
            for i in range(30):
                pred = {
                    'timestamp': (datetime.now() - timedelta(hours=i*4)).isoformat(),
                    'signal': random.choice(signals),
                    'confidence': random.uniform(0.3, 0.8),
                    'current_price': random.uniform(60000, 70000),
                    'indicators': {'scores': {k: random.uniform(0.3, 0.7) for k in signal_gen.weights.keys()}}
                }
                all_predictions.append(pred)
        
        results = validator.validate_predictions(candles, all_predictions, holding_hours=args.holding_hours)
        stats = validator.calculate_stats(results)
        report = ReportGenerator.generate_validation_report(stats)
        print(report)
        
        # 3. 学习
        if len(results) >= validator.min_samples:
            print("\n" + "=" * 50)
            print("步骤3: 自我学习优化")
            print("=" * 50)
            result = learning_engine.learn(results, iterations=args.iterations)
            
            if result['status'] == 'success':
                print("\n✅ 学习完成! 新权重:")
                for k, v in result['new_weights'].items():
                    print(f"  {k}: {v:.3f}")
        else:
            print(f"\n⚠️ 样本不足 ({len(results)}/{validator.min_samples})，跳过学习")
    
    elif args.action == 'history':
        print(f"📜 最近 {args.days} 天预测历史\n")
        pred_files = list(HISTORY_DIR.glob("predictions_*.json"))[-args.days:]
        
        all_preds = []
        for pf in pred_files:
            try:
                with open(pf, 'r') as f:
                    all_preds.extend(json.load(f))
            except Exception:
                pass
        
        if not all_preds:
            print("暂无预测历史")
            return
        
        print(f"共 {len(all_preds)} 条预测\n")
        for pred in all_preds[-20:]:  # 显示最近20条
            dt = datetime.fromisoformat(pred['timestamp']).strftime('%m-%d %H:%M')
            sig = pred['signal']
            conf = pred['confidence'] * 100
            price = pred['current_price']
            print(f"{dt} | {sig:15s} | 置信度: {conf:5.1f}% | 价格: {price:,.0f}")


if __name__ == "__main__":
    main()
