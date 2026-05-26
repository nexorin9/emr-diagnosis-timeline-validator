"""
病历时间线数据解析模块
解析脱敏 JSON 格式的病历事件时间线
"""
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class TimelineData:
    """病历时间线数据"""
    patient_id: str
    admission_times: int  # 住院次数
    admission_time: datetime  # 入院时间
    discharge_time: datetime  # 出院时间
    primary_diagnosis_code: str  # 主诊断编码
    primary_diagnosis_name: str  # 主诊断名称
    primary_diagnosis_time: datetime  # 主诊断录入时间
    events: list = field(default_factory=list)  # 事件列表


@dataclass
class Event:
    """病历事件"""
    event_type: str  # 事件类型：DIAGNOSIS_ADMISSION, DIAGNOSIS_DISCHARGE, ORDER_ANTIBIOTIC, ORDER_OTHER, LAB_ORDER, LAB_RESULT, SURGERY_START
    event_time: datetime  # 事件时间
    # 诊断类事件字段
    diagnosis_code: Optional[str] = None
    diagnosis_name: Optional[str] = None
    # 医嘱类事件字段
    order_code: Optional[str] = None
    order_name: Optional[str] = None
    # 检验类事件字段
    lab_code: Optional[str] = None
    lab_name: Optional[str] = None
    # 手术类事件字段
    surgery_code: Optional[str] = None
    surgery_name: Optional[str] = None


def parse_timeline_json(json_source) -> TimelineData:
    """
    解析 JSON 文件或字符串为 TimelineData 对象

    Args:
        json_source: JSON 文件路径或 JSON 字符串

    Returns:
        TimelineData 对象

    Raises:
        ValueError: JSON 格式无效
    """
    import os

    if isinstance(json_source, (list, dict)):
        data = json_source
    elif isinstance(json_source, str):
        # 检查是否是文件路径
        if os.path.exists(json_source):
            with open(json_source, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            # 尝试作为 JSON 字符串解析
            data = json.loads(json_source)
    else:
        raise ValueError(f"无法解析输入类型: {type(json_source)}")

    # 解析必填字段
    patient_id = data.get('patient_id', '')
    admission_times = int(data.get('admission_times', 1))
    admission_time = _parse_datetime(data.get('admission_time'))
    discharge_time = _parse_datetime(data.get('discharge_time'))
    primary_diagnosis_code = data.get('primary_diagnosis_code', '')
    primary_diagnosis_name = data.get('primary_diagnosis_name', '')
    primary_diagnosis_time = _parse_datetime(data.get('primary_diagnosis_time'))

    # 解析事件列表
    events = []
    for event_data in data.get('events', []):
        event = Event(
            event_type=event_data.get('event_type', ''),
            event_time=_parse_datetime(event_data.get('event_time')),
            diagnosis_code=event_data.get('diagnosis_code'),
            diagnosis_name=event_data.get('diagnosis_name'),
            order_code=event_data.get('order_code'),
            order_name=event_data.get('order_name'),
            lab_code=event_data.get('lab_code'),
            lab_name=event_data.get('lab_name'),
            surgery_code=event_data.get('surgery_code'),
            surgery_name=event_data.get('surgery_name'),
        )
        events.append(event)

    return TimelineData(
        patient_id=patient_id,
        admission_times=admission_times,
        admission_time=admission_time,
        discharge_time=discharge_time,
        primary_diagnosis_code=primary_diagnosis_code,
        primary_diagnosis_name=primary_diagnosis_name,
        primary_diagnosis_time=primary_diagnosis_time,
        events=events
    )


def _parse_datetime(value) -> Optional[datetime]:
    """解析日期时间字符串"""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        # 支持多种日期格式
        formats = [
            '%Y-%m-%dT%H:%M:%S',  # ISO format with T
            '%Y-%m-%dT%H:%M',      # ISO format without seconds
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d %H',
            '%Y-%m-%d',
            '%Y/%m/%d %H:%M:%S',
            '%Y/%m/%d',
        ]
        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
        raise ValueError(f"无法解析日期时间: {value}")
    return None


def validate_data_contract(timeline: TimelineData, strict: bool = False) -> tuple[bool, list[str]]:
    """
    验证必填字段是否存在

    Args:
        timeline: TimelineData 对象
        strict: 严格模式，若为 True 则发现不完整时拒绝验证

    Returns:
        (是否通过, 错误信息列表)
    """
    errors = []

    if not timeline.patient_id:
        errors.append("缺少患者ID (patient_id)")

    if not timeline.admission_time:
        errors.append("缺少入院时间 (admission_time)")

    if not timeline.discharge_time:
        errors.append("缺少出院时间 (discharge_time)")

    if not timeline.primary_diagnosis_code:
        errors.append("缺少主诊断编码 (primary_diagnosis_code)")

    if not timeline.primary_diagnosis_time:
        errors.append("缺少主诊断录入时间 (primary_diagnosis_time)")

    if strict and errors:
        return False, errors

    # 警告而非错误（降级模式）
    return len(errors) == 0, errors