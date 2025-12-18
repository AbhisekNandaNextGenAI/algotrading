"""
Visualization utilities for backtesting results.
Generates charts for equity curves, drawdowns, and trade analysis.
"""

import os
from datetime import datetime
from typing import List, Tuple, Dict
from pathlib import Path


class BacktestVisualizer:
    """
    Generates text-based and file output visualizations for backtest results.
    Works without matplotlib for environments where it's not available.
    """
    
    OUTPUT_DIR = Path(__file__).parent.parent / "reports"
    
    def __init__(self):
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self._has_matplotlib = False
        try:
            import matplotlib
            matplotlib.use('Agg')  # Non-interactive backend
            import matplotlib.pyplot as plt
            import matplotlib.dates as mdates
            self._has_matplotlib = True
            self.plt = plt
            self.mdates = mdates
        except ImportError:
            print("⚠️  matplotlib not available. Using text-based visualization.")
    
    def plot_equity_curve(self, equity_curve: List[Tuple[datetime, float]], 
                          strategy_name: str, initial_balance: float,
                          save_path: str = None) -> str:
        """
        Plot equity curve over time.
        
        Args:
            equity_curve: List of (timestamp, equity) tuples
            strategy_name: Name of the strategy
            initial_balance: Starting balance
            save_path: Optional path to save the chart
            
        Returns:
            Path to saved chart or text representation
        """
        if not equity_curve:
            return "No equity data available"
        
        timestamps = [e[0] for e in equity_curve]
        equities = [e[1] for e in equity_curve]
        
        if self._has_matplotlib:
            return self._plot_equity_matplotlib(timestamps, equities, strategy_name, 
                                                 initial_balance, save_path)
        else:
            return self._plot_equity_text(timestamps, equities, strategy_name, initial_balance)
    
    def _plot_equity_matplotlib(self, timestamps, equities, strategy_name, 
                                 initial_balance, save_path) -> str:
        """Create matplotlib equity curve chart"""
        fig, (ax1, ax2) = self.plt.subplots(2, 1, figsize=(12, 8), 
                                             gridspec_kw={'height_ratios': [3, 1]})
        
        # Equity curve
        ax1.plot(timestamps, equities, 'b-', linewidth=1.5, label='Equity')
        ax1.axhline(y=initial_balance, color='gray', linestyle='--', 
                    label='Initial Balance', alpha=0.7)
        ax1.fill_between(timestamps, initial_balance, equities, 
                         where=[e >= initial_balance for e in equities],
                         alpha=0.3, color='green')
        ax1.fill_between(timestamps, initial_balance, equities,
                         where=[e < initial_balance for e in equities],
                         alpha=0.3, color='red')
        
        ax1.set_title(f'{strategy_name} - Equity Curve', fontsize=14, fontweight='bold')
        ax1.set_ylabel('Equity ($)')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)
        ax1.xaxis.set_major_formatter(self.mdates.DateFormatter('%m/%d'))
        
        # Calculate and plot drawdown
        peak = initial_balance
        drawdowns = []
        for eq in equities:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak * 100
            drawdowns.append(dd)
        
        ax2.fill_between(timestamps, 0, drawdowns, color='red', alpha=0.5)
        ax2.set_ylabel('Drawdown (%)')
        ax2.set_xlabel('Date')
        ax2.grid(True, alpha=0.3)
        ax2.xaxis.set_major_formatter(self.mdates.DateFormatter('%m/%d'))
        ax2.invert_yaxis()
        
        self.plt.tight_layout()
        
        # Save
        if save_path is None:
            save_path = self.OUTPUT_DIR / f"{strategy_name.lower().replace(' ', '_')}_equity.png"
        
        self.plt.savefig(save_path, dpi=150, bbox_inches='tight')
        self.plt.close()
        
        return str(save_path)
    
    def _plot_equity_text(self, timestamps, equities, strategy_name, initial_balance) -> str:
        """Create text-based equity visualization"""
        width = 60
        height = 15
        
        min_eq = min(equities)
        max_eq = max(equities)
        eq_range = max_eq - min_eq if max_eq != min_eq else 1
        
        # Downsample data points
        step = max(1, len(equities) // width)
        sampled = equities[::step][:width]
        
        lines = [f"\n{'='*62}"]
        lines.append(f"  {strategy_name} Equity Curve (Text Mode)")
        lines.append(f"{'='*62}")
        lines.append(f"  Max: ${max_eq:,.2f}  |  Min: ${min_eq:,.2f}  |  Final: ${equities[-1]:,.2f}")
        lines.append(f"{'─'*62}")
        
        # Create ASCII chart
        chart = [[' ' for _ in range(width)] for _ in range(height)]
        
        for i, eq in enumerate(sampled):
            y = int((eq - min_eq) / eq_range * (height - 1))
            y = height - 1 - y  # Flip Y axis
            if 0 <= y < height:
                chart[y][i] = '█'
        
        # Add Y-axis labels
        for row_idx, row in enumerate(chart):
            y_val = max_eq - (row_idx / (height - 1)) * eq_range
            line = f"${y_val:>8,.0f} │{''.join(row)}│"
            lines.append(line)
        
        lines.append(f"{'─'*62}")
        
        return '\n'.join(lines)
    
    def plot_comparison(self, results: Dict, save_path: str = None) -> str:
        """
        Create comparison chart of multiple strategies.
        
        Args:
            results: Dict of strategy_name -> BacktestResult
            save_path: Optional path to save chart
        """
        if self._has_matplotlib:
            return self._plot_comparison_matplotlib(results, save_path)
        else:
            return self._plot_comparison_text(results)
    
    def _plot_comparison_matplotlib(self, results: Dict, save_path: str = None) -> str:
        """Create matplotlib comparison chart"""
        fig, ax = self.plt.subplots(figsize=(12, 6))
        
        colors = ['#2ecc71', '#3498db', '#9b59b6', '#e74c3c', '#f39c12']
        
        for idx, (name, result) in enumerate(results.items()):
            if result.equity_curve:
                timestamps = [e[0] for e in result.equity_curve]
                equities = [e[1] for e in result.equity_curve]
                
                # Normalize to percentage returns
                returns = [(e / result.initial_balance - 1) * 100 for e in equities]
                
                color = colors[idx % len(colors)]
                ax.plot(timestamps, returns, linewidth=1.5, 
                        label=f"{result.strategy_name} ({returns[-1]:+.1f}%)",
                        color=color)
        
        ax.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax.set_title('Strategy Comparison - Returns Over Time', fontsize=14, fontweight='bold')
        ax.set_ylabel('Return (%)')
        ax.set_xlabel('Date')
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)
        ax.xaxis.set_major_formatter(self.mdates.DateFormatter('%m/%d'))
        
        self.plt.tight_layout()
        
        if save_path is None:
            save_path = self.OUTPUT_DIR / f"strategy_comparison.png"
        
        self.plt.savefig(save_path, dpi=150, bbox_inches='tight')
        self.plt.close()
        
        return str(save_path)
    
    def _plot_comparison_text(self, results: Dict) -> str:
        """Text-based strategy comparison"""
        lines = ["\n" + "=" * 60]
        lines.append("  STRATEGY COMPARISON (Returns)")
        lines.append("=" * 60)
        
        # Bar chart style comparison
        max_return = max(
            (r.final_balance - r.initial_balance) / r.initial_balance * 100 
            for r in results.values()
        )
        min_return = min(
            (r.final_balance - r.initial_balance) / r.initial_balance * 100 
            for r in results.values()
        )
        
        for name, result in results.items():
            ret = (result.final_balance - result.initial_balance) / result.initial_balance * 100
            bar_width = int(abs(ret) / max(abs(max_return), abs(min_return), 1) * 30)
            
            if ret >= 0:
                bar = '█' * bar_width
                lines.append(f"  {result.strategy_name:<18} |{bar:<30} {ret:+.2f}%")
            else:
                bar = '█' * bar_width
                lines.append(f"  {result.strategy_name:<18} {bar:>30}| {ret:+.2f}%")
        
        lines.append("=" * 60)
        return '\n'.join(lines)
    
    def generate_report(self, results: Dict, output_path: str = None) -> str:
        """
        Generate a complete HTML report with all visualizations.
        
        Args:
            results: Dict of strategy_name -> BacktestResult
            output_path: Path for HTML report
            
        Returns:
            Path to generated report
        """
        if output_path is None:
            output_path = self.OUTPUT_DIR / f"backtest_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        
        html = self._generate_html_report(results)
        
        with open(output_path, 'w') as f:
            f.write(html)
        
        return str(output_path)
    
    def _generate_html_report(self, results: Dict) -> str:
        """Generate HTML report content"""
        html = """<!DOCTYPE html>
<html>
<head>
    <title>Backtest Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #1a1a2e; color: #eee; }
        h1 { color: #00d4ff; border-bottom: 2px solid #00d4ff; padding-bottom: 10px; }
        h2 { color: #00ff88; margin-top: 30px; }
        table { border-collapse: collapse; width: 100%; margin: 20px 0; }
        th, td { border: 1px solid #333; padding: 12px; text-align: right; }
        th { background: #16213e; color: #00d4ff; }
        tr:nth-child(even) { background: #1f2940; }
        .positive { color: #00ff88; }
        .negative { color: #ff4757; }
        .metric-card { 
            display: inline-block; 
            background: #16213e; 
            padding: 20px; 
            margin: 10px; 
            border-radius: 10px;
            min-width: 150px;
            text-align: center;
        }
        .metric-value { font-size: 24px; font-weight: bold; color: #00d4ff; }
        .metric-label { font-size: 12px; color: #888; margin-top: 5px; }
        .winner { background: linear-gradient(135deg, #00ff88 0%, #00d4ff 100%); 
                  -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    </style>
</head>
<body>
    <h1>📊 Backtest Report</h1>
    <p>Generated: """ + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + """</p>
"""
        
        # Summary cards
        html += "<h2>Summary</h2><div>"
        for name, result in results.items():
            result.calculate_metrics()
            ret = (result.final_balance - result.initial_balance) / result.initial_balance * 100
            color_class = 'positive' if ret >= 0 else 'negative'
            
            html += f"""
            <div class="metric-card">
                <div class="metric-label">{result.strategy_name}</div>
                <div class="metric-value {color_class}">${result.final_balance:,.2f}</div>
                <div class="metric-label {color_class}">{ret:+.2f}%</div>
            </div>
            """
        html += "</div>"
        
        # Detailed table
        html += """
        <h2>Detailed Results</h2>
        <table>
            <tr>
                <th>Metric</th>
        """
        
        for name, result in results.items():
            html += f"<th>{result.strategy_name}</th>"
        
        html += "</tr>"
        
        metrics = [
            ('Initial Balance', lambda r: f"${r.initial_balance:,.2f}"),
            ('Final Balance', lambda r: f"${r.final_balance:,.2f}"),
            ('Net P&L', lambda r: f"${r.final_balance - r.initial_balance:,.2f}"),
            ('Return', lambda r: f"{(r.final_balance - r.initial_balance) / r.initial_balance * 100:+.2f}%"),
            ('Total Trades', lambda r: str(r.total_trades)),
            ('Win Rate', lambda r: f"{r.win_rate:.1f}%"),
            ('Profit Factor', lambda r: f"{r.profit_factor:.2f}"),
            ('Max Drawdown', lambda r: f"{r.max_drawdown:.2f}%"),
        ]
        
        for metric_name, metric_fn in metrics:
            html += f"<tr><td><strong>{metric_name}</strong></td>"
            for name, result in results.items():
                value = metric_fn(result)
                html += f"<td>{value}</td>"
            html += "</tr>"
        
        html += "</table>"
        
        # Winner
        best = max(results.values(), key=lambda x: x.final_balance)
        html += f"""
        <h2>🏆 Winner</h2>
        <p class="winner" style="font-size: 28px;">{best.strategy_name}</p>
        <p>Final Balance: ${best.final_balance:,.2f}</p>
        """
        
        html += "</body></html>"
        return html


# Singleton instance
visualizer = BacktestVisualizer()
