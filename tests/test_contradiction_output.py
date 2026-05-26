"""
矛盾输出模块测试
"""
import json
import pytest
from src.timeline_engine import Contradiction
from src.contradiction_output import (
    format_contradiction_list, to_json, to_html,
    get_severity_color, get_severity_icon
)


class TestContradictionOutput:
    """测试矛盾输出功能"""

    def test_format_contradiction_list_empty(self):
        """测试空矛盾列表格式化"""
        result = format_contradiction_list([])
        assert "未发现矛盾" in result

    def test_format_contradiction_list_with_items(self):
        """测试有矛盾时的格式化"""
        contradictions = [
            Contradiction(
                contradiction_type="TEST_TYPE",
                field_pairs=[("field1", "field2")],
                description="测试矛盾描述",
                severity="WARNING"
            )
        ]
        result = format_contradiction_list(contradictions)
        assert "测试矛盾描述" in result
        assert "警告" in result

    def test_to_json_empty(self):
        """测试空矛盾列表 JSON 序列化"""
        result = to_json([])
        data = json.loads(result)
        assert data["total"] == 0
        assert len(data["contradictions"]) == 0

    def test_to_json_with_items(self):
        """测试有矛盾时的 JSON 序列化"""
        contradictions = [
            Contradiction(
                contradiction_type="TEST_TYPE",
                field_pairs=[("field1", "field2")],
                description="测试矛盾描述",
                severity="WARNING"
            )
        ]
        result = to_json(contradictions)
        data = json.loads(result)
        assert data["total"] == 1
        assert data["contradictions"][0]["severity"] == "WARNING"

    def test_get_severity_color(self):
        """测试严重等级颜色"""
        assert get_severity_color("CRITICAL") == "#dc3545"
        assert get_severity_color("WARNING") == "#fd7e14"
        assert get_severity_color("INFO") == "#0d6efd"
        assert get_severity_color("UNKNOWN") == "#6c757d"

    def test_get_severity_icon(self):
        """测试严重等级图标"""
        assert "⛔" in get_severity_icon("CRITICAL")
        assert "⚠️" in get_severity_icon("WARNING")
        assert "ℹ️" in get_severity_icon("INFO")

    def test_to_html_empty(self):
        """测试空矛盾列表 HTML 渲染"""
        result = to_html([])
        assert "未发现矛盾" in result

    def test_to_html_with_items(self):
        """测试有矛盾时的 HTML 渲染"""
        import json
        contradictions = [
            Contradiction(
                contradiction_type="TEST_TYPE",
                field_pairs=[("field1", "field2")],
                description="测试矛盾描述",
                severity="WARNING"
            )
        ]
        result = to_html(contradictions)
        assert "测试矛盾描述" in result
        assert "#fd7e14" in result or "WARNING" in result