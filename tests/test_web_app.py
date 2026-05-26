"""
Web应用测试
测试 FastAPI Web 单页的端点响应
"""
import pytest
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.web_app import app

client = TestClient(app)


def test_index_page():
    """测试 GET / 返回 200"""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")


def test_validate_manual_form_success():
    """测试 POST /validate 手动表单提交 - 正常病例（仅有参考级矛盾）"""
    # 感染类诊断 + 有抗生素 + 有检验 -> 无严重矛盾
    # J18 映射到 LAB001, LAB002 检验，所以需要提供检验才能避免 WARNING
    form_data = {
        "patient_id": "<PATIENT_001>",
        "admission_times": "1",
        "admission_time": "2024-01-15T08:00:00",
        "discharge_time": "2024-01-20T12:00:00",
        "primary_diagnosis_code": "J18",
        "primary_diagnosis_name": "肺炎",
        "primary_diagnosis_time": "2024-01-15T09:00:00",
        # 提供抗生素 AND 检验 -> 无 WARNING
        "events_json": '[{"event_type": "ORDER_ANTIBIOTIC", "event_time": "2024-01-15T10:00:00", "order_code": "MED001", "order_name": "头孢曲松"}, {"event_type": "LAB_ORDER", "event_time": "2024-01-15T11:00:00", "lab_code": "LAB001", "lab_name": "血常规"}, {"event_type": "LAB_ORDER", "event_time": "2024-01-15T11:00:00", "lab_code": "LAB002", "lab_name": "CRP"}]'
    }
    response = client.post("/validate", data=form_data)
    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    # 有抗生素且有检验，应无 WARNING 或 CRITICAL 矛盾
    warnings = [c for c in result["contradictions"] if c["severity"] in ("WARNING", "CRITICAL")]
    assert len(warnings) == 0


def test_validate_manual_form_with_contradiction():
    """测试 POST /validate 手动表单提交 - 矛盾病例（感染类诊断无抗生素）"""
    form_data = {
        "patient_id": "<PATIENT_002>",
        "admission_times": "1",
        "admission_time": "2024-01-15T08:00:00",
        "discharge_time": "2024-01-20T12:00:00",
        "primary_diagnosis_code": "J18",
        "primary_diagnosis_name": "肺炎",
        "primary_diagnosis_time": "2024-01-15T09:00:00",
        "events_json": '[]'  # 无抗生素医嘱，应触发 WARNING
    }
    response = client.post("/validate", data=form_data)
    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    assert result["total_contradictions"] >= 1
    # 检查是否有 WARNING 级别的矛盾
    warnings = [c for c in result["contradictions"] if c["severity"] == "WARNING"]
    assert len(warnings) >= 1


def test_validate_manual_form_missing_required():
    """测试 POST /validate 缺少必填字段"""
    form_data = {
        "patient_id": "<PATIENT_003>",
        # 缺少其他必填字段
        "admission_times": "1",
        "admission_time": "",
        "discharge_time": "",
        "primary_diagnosis_code": "",
        "primary_diagnosis_name": "",
        "primary_diagnosis_time": "",
        "events_json": "[]"
    }
    response = client.post("/validate", data=form_data)
    assert response.status_code == 400


def test_validate_json_file_success():
    """测试 POST /validate/json 上传正常 JSON 文件"""
    import io
    import json

    json_data = {
        "patient_id": "<PATIENT_004>",
        "admission_times": 1,
        "admission_time": "2024-01-15T08:00:00",
        "discharge_time": "2024-01-20T12:00:00",
        "primary_diagnosis_code": "J18",
        "primary_diagnosis_name": "肺炎",
        "primary_diagnosis_time": "2024-01-15T09:00:00",
        "events": [
            {
                "event_type": "ORDER_ANTIBIOTIC",
                "event_time": "2024-01-15T10:00:00",
                "order_code": "MED001",
                "order_name": "头孢曲松"
            },
            {
                "event_type": "LAB_ORDER",
                "event_time": "2024-01-15T11:00:00",
                "lab_code": "LAB001",
                "lab_name": "血常规"
            },
            {
                "event_type": "LAB_ORDER",
                "event_time": "2024-01-15T11:00:00",
                "lab_code": "LAB002",
                "lab_name": "CRP"
            }
        ]
    }

    files = {"file": ("test.json", io.BytesIO(json.dumps(json_data, ensure_ascii=False).encode("utf-8")))}
    response = client.post("/validate/json", files=files)
    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    # 有抗生素且有检验，应无 WARNING 或 CRITICAL 矛盾
    warnings = [c for c in result["contradictions"] if c["severity"] in ("WARNING", "CRITICAL")]
    assert len(warnings) == 0


def test_validate_json_file_with_warning():
    """测试 POST /validate/json 上传矛盾 JSON 文件"""
    import io
    import json

    json_data = {
        "patient_id": "<PATIENT_005>",
        "admission_times": 1,
        "admission_time": "2024-01-15T08:00:00",
        "discharge_time": "2024-01-20T12:00:00",
        "primary_diagnosis_code": "J18",
        "primary_diagnosis_name": "肺炎",
        "primary_diagnosis_time": "2024-01-15T09:00:00",
        "events": []  # 无抗生素，应触发 WARNING
    }

    files = {"file": ("test_warning.json", io.BytesIO(json.dumps(json_data, ensure_ascii=False).encode("utf-8")))}
    response = client.post("/validate/json", files=files)
    assert response.status_code == 200
    result = response.json()
    assert result["success"] is True
    assert result["total_contradictions"] >= 1


def test_validate_invalid_json():
    """测试 POST /validate/json 上传无效 JSON"""
    import io

    files = {"file": ("invalid.json", io.BytesIO(b"not valid json"))}
    response = client.post("/validate/json", files=files)
    assert response.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])