# tools/chart_tool.py

"""
Chart generation tool for financial data visualization.
Uses Matplotlib and Plotly for creating financial charts.
"""

import os
from typing import Dict, Any, List, Optional
from datetime import datetime
from .base_tool import BaseTool

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False


class ChartTool(BaseTool):
    """Tool for generating financial charts and visualizations."""
    
    name = "chart_tool"
    description = "Generate financial charts and trend visualizations"
    
    def __init__(self, output_dir: str = "./charts"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
    
    def run(
        self,
        data: List[Dict],
        chart_type: str = "line",
        title: str = "Financial Chart",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate a chart from financial data.
        
        Args:
            data: List of data points with 'date' and 'value' keys
            chart_type: Type of chart - "line", "candlestick", "bar", "area"
            title: Chart title
            
        Returns:
            Dict with chart file path and metadata
        """
        if not MATPLOTLIB_AVAILABLE and not PLOTLY_AVAILABLE:
            return {"error": "No charting library available. Install matplotlib or plotly."}
        
        chart_functions = {
            "line": self._create_line_chart,
            "candlestick": self._create_candlestick_chart,
            "bar": self._create_bar_chart,
            "area": self._create_area_chart,
        }
        
        if chart_type not in chart_functions:
            return {"error": f"Unknown chart type: {chart_type}. Available: {list(chart_functions.keys())}"}
        
        return chart_functions[chart_type](data, title, **kwargs)
    
    def _create_line_chart(
        self,
        data: List[Dict],
        title: str,
        x_key: str = "date",
        y_key: str = "close",
        **kwargs
    ) -> Dict[str, Any]:
        """Create a line chart."""
        if not MATPLOTLIB_AVAILABLE:
            return {"error": "matplotlib not installed"}
        
        try:
            dates = [d.get(x_key) for d in data]
            values = [d.get(y_key) for d in data]
            
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.plot(dates, values, linewidth=2, color='#2563eb')
            
            ax.set_title(title, fontsize=14, fontweight='bold')
            ax.set_xlabel('Date')
            ax.set_ylabel('Price')
            ax.grid(True, alpha=0.3)
            
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            filename = f"line_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.savefig(filepath, dpi=150)
            plt.close()
            
            return {
                "success": True,
                "chart_type": "line",
                "file_path": filepath,
                "title": title
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def _create_candlestick_chart(
        self,
        data: List[Dict],
        title: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Create a candlestick chart (requires plotly)."""
        if not PLOTLY_AVAILABLE:
            return {"error": "plotly not installed. Install with: pip install plotly"}
        
        try:
            fig = go.Figure(data=[go.Candlestick(
                x=[d.get('date') for d in data],
                open=[d.get('open') for d in data],
                high=[d.get('high') for d in data],
                low=[d.get('low') for d in data],
                close=[d.get('close') for d in data]
            )])
            
            fig.update_layout(
                title=title,
                xaxis_title='Date',
                yaxis_title='Price',
                xaxis_rangeslider_visible=False
            )
            
            filename = f"candlestick_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            filepath = os.path.join(self.output_dir, filename)
            fig.write_html(filepath)
            
            return {
                "success": True,
                "chart_type": "candlestick",
                "file_path": filepath,
                "title": title
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def _create_bar_chart(
        self,
        data: List[Dict],
        title: str,
        x_key: str = "date",
        y_key: str = "volume",
        **kwargs
    ) -> Dict[str, Any]:
        """Create a bar chart."""
        if not MATPLOTLIB_AVAILABLE:
            return {"error": "matplotlib not installed"}
        
        try:
            dates = [d.get(x_key) for d in data]
            values = [d.get(y_key) for d in data]
            
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.bar(range(len(dates)), values, color='#10b981', alpha=0.8)
            
            ax.set_title(title, fontsize=14, fontweight='bold')
            ax.set_xlabel('Date')
            ax.set_ylabel('Volume')
            
            step = max(1, len(dates) // 10)
            ax.set_xticks(range(0, len(dates), step))
            ax.set_xticklabels([dates[i] for i in range(0, len(dates), step)], rotation=45)
            
            plt.tight_layout()
            
            filename = f"bar_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.savefig(filepath, dpi=150)
            plt.close()
            
            return {
                "success": True,
                "chart_type": "bar",
                "file_path": filepath,
                "title": title
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def _create_area_chart(
        self,
        data: List[Dict],
        title: str,
        x_key: str = "date",
        y_key: str = "close",
        **kwargs
    ) -> Dict[str, Any]:
        """Create an area chart."""
        if not MATPLOTLIB_AVAILABLE:
            return {"error": "matplotlib not installed"}
        
        try:
            dates = [d.get(x_key) for d in data]
            values = [d.get(y_key) for d in data]
            
            fig, ax = plt.subplots(figsize=(12, 6))
            ax.fill_between(range(len(dates)), values, alpha=0.4, color='#6366f1')
            ax.plot(range(len(dates)), values, linewidth=2, color='#6366f1')
            
            ax.set_title(title, fontsize=14, fontweight='bold')
            ax.set_xlabel('Date')
            ax.set_ylabel('Price')
            ax.grid(True, alpha=0.3)
            
            step = max(1, len(dates) // 10)
            ax.set_xticks(range(0, len(dates), step))
            ax.set_xticklabels([dates[i] for i in range(0, len(dates), step)], rotation=45)
            
            plt.tight_layout()
            
            filename = f"area_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.savefig(filepath, dpi=150)
            plt.close()
            
            return {
                "success": True,
                "chart_type": "area",
                "file_path": filepath,
                "title": title
            }
            
        except Exception as e:
            return {"error": str(e)}
