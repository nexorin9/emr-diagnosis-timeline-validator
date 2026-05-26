"""
矛盾输出模块
生成结构化矛盾提示清单（含严重等级）
"""
import json
from typing import List
from src.timeline_engine import Contradiction


def format_contradiction_list(contradictions: List[Contradiction]) -> str:
    """
    将矛盾列表格式化为可读文本

    Args:
        contradictions: 矛盾列表

    Returns:
        格式化的文本字符串
    """
    if not contradictions:
        return "未发现矛盾。"

    lines = ["=" * 50, "病历时间线矛盾检测报告", "=" * 50, ""]

    # 按严重等级分组
    critical = [c for c in contradictions if c.severity == "CRITICAL"]
    warning = [c for c in contradictions if c.severity == "WARNING"]
    info = [c for c in contradictions if c.severity == "INFO"]

    if critical:
        lines.append(f"【严重】({len(critical)}项)")
        for i, c in enumerate(critical, 1):
            lines.append(f"  {i}. {c.description}")
        lines.append("")

    if warning:
        lines.append(f"【警告】({len(warning)}项)")
        for i, c in enumerate(warning, 1):
            lines.append(f"  {i}. {c.description}")
        lines.append("")

    if info:
        lines.append(f"【参考】({len(info)}项)")
        for i, c in enumerate(info, 1):
            lines.append(f"  {i}. {c.description}")
        lines.append("")

    lines.append("=" * 50)
    lines.append(f"共检测到 {len(contradictions)} 个矛盾")

    return "\n".join(lines)


def to_json(contradictions: List[Contradiction]) -> str:
    """
    将矛盾列表序列化为 JSON

    Args:
        contradictions: 矛盾列表

    Returns:
        JSON 字符串
    """
    result = {
        "total": len(contradictions),
        "contradictions": []
    }

    for c in contradictions:
        result["contradictions"].append({
            "type": c.contradiction_type,
            "fields": c.field_pairs,
            "description": c.description,
            "severity": c.severity
        })

    return json.dumps(result, ensure_ascii=False, indent=2)


def get_severity_color(severity: str) -> str:
    """
    根据严重等级返回颜色代码

    Args:
        severity: 严重等级（CRITICAL/WARNING/INFO）

    Returns:
        颜色代码
    """
    colors = {
        "CRITICAL": "#dc3545",  # 红色
        "WARNING": "#fd7e14",   # 橙色
        "INFO": "#0d6efd"       # 蓝色
    }
    return colors.get(severity, "#6c757d")  # 默认灰色


def to_html(contradictions: List[Contradiction]) -> str:
    """
    将矛盾列表渲染为 HTML 片段

    Args:
        contradictions: 矛盾列表

    Returns:
        HTML 片段
    """
    if not contradictions:
        return """
        <div class="no-contradiction">
            <span class="icon">✓</span>
            <span>未发现矛盾</span>
        </div>
        """

    html_parts = ['<div class="contradiction-list">']

    for c in contradictions:
        color = get_severity_color(c.severity)
        severity_label = {
            "CRITICAL": "严重",
            "WARNING": "警告",
            "INFO": "参考"
        }.get(c.severity, c.severity)

        html_parts.append(f'''
        <div class="contradiction-item" style="border-left: 4px solid {color};">
            <div class="severity-badge" style="background-color: {color};">{severity_label}</div>
            <div class="description">{c.description}</div>
        </div>
        ''')

    html_parts.append('</div>')

    return "\n".join(html_parts)


def get_severity_icon(severity: str) -> str:
    """
    根据严重等级返回图标

    Args:
        severity: 严重等级

    Returns:
        图标字符
    """
    icons = {
        "CRITICAL": "⛔",
        "WARNING": "⚠️",
        "INFO": "ℹ️"
    }
    return icons.get(severity, "📋")