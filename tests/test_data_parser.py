"""
数据解析模块测试
"""
import pytest
import json
from datetime import datetime
from src.data_parser import (
    TimelineData, Event, parse_timeline_json, validate_data_contract
)


class TestDataParser:
    """测试数据解析功能"""

    def test_parse_valid_json(self):
        """测试正常 JSON 解析"""
        json_data = {
            "patient_id": "<PATIENT_001>",
            "admission_times": 1,
            "admission_time": "2025-01-15 09:00:00",
            "discharge_time": "2025-01-22 10:00:00",
            "primary_diagnosis_code": "J18.901",
            "primary_diagnosis_name": "肺炎",
            "primary_diagnosis_time": "2025-01-15 10:30:00",
            "events": [
                {
                    "event_type": "ORDER_ANTIBIOTIC",
                    "event_time": "2025-01-15 11:00:00",
                    "order_code": "A001",
                    "order_name": "头孢曲松"
                }
            ]
        }

        timeline = parse_timeline_json(json_data)

        assert timeline.patient_id == "<PATIENT_001>"
        assert timeline.admission_times == 1
        assert timeline.primary_diagnosis_code == "J18.901"
        assert timeline.primary_diagnosis_name == "肺炎"
        assert len(timeline.events) == 1
        assert timeline.events[0].event_type == "ORDER_ANTIBIOTIC"

    def test_parse_json_file(self, tmp_path):
        """测试从文件解析 JSON"""
        json_data = {
            "patient_id": "<PATIENT_002>",
            "admission_times": 2,
            "admission_time": "2025-02-01 08:00:00",
            "discharge_time": "2025-02-10 12:00:00",
            "primary_diagnosis_code": "K35.901",
            "primary_diagnosis_name": "急性阑尾炎",
            "primary_diagnosis_time": "2025-02-01 09:00:00",
            "events": []
        }

        file_path = tmp_path / "test_timeline.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f)

        timeline = parse_timeline_json(str(file_path))

        assert timeline.patient_id == "<PATIENT_002>"
        assert timeline.admission_times == 2

    def test_validate_data_contract_success(self):
        """测试必填字段验证通过"""
        timeline = TimelineData(
            patient_id="<PATIENT_001>",
            admission_times=1,
            admission_time=datetime(2025, 1, 15, 9, 0, 0),
            discharge_time=datetime(2025, 1, 22, 10, 0, 0),
            primary_diagnosis_code="J18.901",
            primary_diagnosis_name="肺炎",
            primary_diagnosis_time=datetime(2025, 1, 15, 10, 30, 0),
            events=[]
        )

        is_valid, errors = validate_data_contract(timeline)

        assert is_valid is True
        assert len(errors) == 0

    def test_validate_data_contract_missing_fields(self):
        """测试缺少必填字段时的行为"""
        timeline = TimelineData(
            patient_id="",
            admission_times=1,
            admission_time=None,
            discharge_time=datetime(2025, 1, 22, 10, 0, 0),
            primary_diagnosis_code="J18.901",
            primary_diagnosis_name="肺炎",
            primary_diagnosis_time=datetime(2025, 1, 15, 10, 30, 0),
            events=[]
        )

        is_valid, errors = validate_data_contract(timeline, strict=False)

        # 降级模式：返回警告而非失败
        assert len(errors) > 0
        assert any("患者ID" in e for e in errors)
        assert any("入院时间" in e for e in errors)

    def test_validate_data_contract_strict_mode(self):
        """测试严格模式"""
        timeline = TimelineData(
            patient_id="",
            admission_times=1,
            admission_time=None,
            discharge_time=datetime(2025, 1, 22, 10, 0, 0),
            primary_diagnosis_code="J18.901",
            primary_diagnosis_name="肺炎",
            primary_diagnosis_time=datetime(2025, 1, 15, 10, 30, 0),
            events=[]
        )

        is_valid, errors = validate_data_contract(timeline, strict=True)

        # 严格模式：发现不完整时拒绝验证
        assert is_valid is False
        assert len(errors) > 0

    def test_empty_events_list(self):
        """测试空事件列表处理"""
        json_data = {
            "patient_id": "<PATIENT_003>",
            "admission_times": 1,
            "admission_time": "2025-03-01 08:00:00",
            "discharge_time": "2025-03-05 12:00:00",
            "primary_diagnosis_code": "K35.901",
            "primary_diagnosis_name": "急性阑尾炎",
            "primary_diagnosis_time": "2025-03-01 09:00:00",
            "events": []
        }

        timeline = parse_timeline_json(json_data)

        assert timeline.patient_id == "<PATIENT_003>"
        assert len(timeline.events) == 0

    def test_invalid_datetime_format(self):
        """测试无效日期格式时的错误处理"""
        json_data = {
            "patient_id": "<PATIENT_004>",
            "admission_times": 1,
            "admission_time": "2025-01-15",  # 缺少时间部分
            "discharge_time": "2025-01-22 10:00:00",
            "primary_diagnosis_code": "J18.901",
            "primary_diagnosis_name": "肺炎",
            "primary_diagnosis_time": "2025-01-15 10:30:00",
            "events": []
        }

        # 这个应该能解析，因为支持短格式
        timeline = parse_timeline_json(json_data)
        assert timeline.admission_time is not None

    def test_invalid_json_format(self):
        """测试无效 JSON 格式时的错误处理"""
        invalid_json = "{ invalid json }"

        with pytest.raises(json.JSONDecodeError):
            parse_timeline_json(invalid_json)