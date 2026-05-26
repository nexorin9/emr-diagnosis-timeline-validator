"""
CLI 模块测试
"""
import pytest
import json
import os
from src.cli import validate_file, _generate_html_report


def test_validate_normal_case(tmp_path):
    """测试正常病例验证"""
    # 创建测试 JSON 文件
    test_file = tmp_path / "test_normal.json"
    test_file.write_text(json.dumps({
        "patient_id": "<PATIENT_ID>",
        "admission_times": 1,
        "admission_time": "2024-01-15T09:00:00",
        "discharge_time": "2024-01-22T10:00:00",
        "primary_diagnosis_code": "J18.9",
        "primary_diagnosis_name": "肺炎",
        "primary_diagnosis_time": "2024-01-15T10:30:00",
        "events": [
            {
                "event_type": "ORDER_ANTIBIOTIC",
                "event_time": "2024-01-15T14:00:00",
                "order_code": "ORD001",
                "order_name": "注射用头孢曲松钠"
            },
            {
                "event_type": "LAB_ORDER",
                "event_time": "2024-01-15T10:00:00",
                "lab_code": "LAB001",
                "lab_name": "血常规"
            },
            {
                "event_type": "LAB_ORDER",
                "event_time": "2024-01-15T10:05:00",
                "lab_code": "LAB002",
                "lab_name": "C反应蛋白"
            }
        ]
    }), encoding='utf-8')

    result = validate_file(str(test_file))
    assert result == 0  # 无矛盾（感染类诊断有抗生素，且检验项目完整）


def test_validate_contradiction_warning(tmp_path):
    """测试矛盾病例（感染类诊断无抗生素）"""
    test_file = tmp_path / "test_contradiction.json"
    test_file.write_text(json.dumps({
        "patient_id": "<PATIENT_ID>",
        "admission_times": 1,
        "admission_time": "2024-01-15T09:00:00",
        "discharge_time": "2024-01-22T10:00:00",
        "primary_diagnosis_code": "J18.9",
        "primary_diagnosis_name": "肺炎",
        "primary_diagnosis_time": "2024-01-15T10:30:00",
        "events": [
            {
                "event_type": "LAB_ORDER",
                "event_time": "2024-01-15T10:00:00",
                "lab_code": "LAB001",
                "lab_name": "血常规"
            }
        ]
    }), encoding='utf-8')

    result = validate_file(str(test_file))
    assert result >= 1  # 应该有矛盾


def test_validate_nonexistent_file():
    """测试文件不存在的情况"""
    result = validate_file("nonexistent_file.json")
    assert result == -1


def test_validate_invalid_json(tmp_path):
    """测试无效 JSON 格式"""
    test_file = tmp_path / "test_invalid.json"
    test_file.write_text("not valid json", encoding='utf-8')

    result = validate_file(str(test_file))
    assert result == -1


def test_html_report_generation(tmp_path):
    """测试 HTML 报告生成"""
    from src.data_parser import TimelineData
    from src.timeline_engine import Contradiction
    from datetime import datetime

    timeline = TimelineData(
        patient_id="<TEST_ID>",
        admission_times=1,
        admission_time=datetime(2024, 1, 15, 9, 0, 0),
        discharge_time=datetime(2024, 1, 22, 10, 0, 0),
        primary_diagnosis_code="J18.9",
        primary_diagnosis_name="肺炎",
        primary_diagnosis_time=datetime(2024, 1, 15, 10, 30, 0),
        events=[]
    )

    contradictions = [
        Contradiction(
            contradiction_type="TEST_CONTRADICTION",
            field_pairs=[("a", "b")],
            description="测试矛盾",
            severity="WARNING"
        )
    ]

    html = _generate_html_report(timeline, contradictions)
    assert "病历时间线矛盾检测报告" in html
    assert "测试矛盾" in html


if __name__ == '__main__':
    pytest.main([__file__, '-v'])