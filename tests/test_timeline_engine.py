"""
时序规则引擎测试
"""
import pytest
from datetime import datetime, timedelta
from src.timeline_engine import (
    EventType, TimelineEvent, Contradiction,
    AntibioticContradictionRule, LabOrderContradictionRule,
    SurgeryContradictionRule, TimelineValidator
)


class TestTimelineEngine:
    """测试时序规则引擎"""

    def test_antibiotic_rule_with_infection_and_antibiotic(self):
        """感染类诊断 + 有抗生素 = 无矛盾"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = [
            TimelineEvent(
                event_type=EventType.ORDER_ANTIBIOTIC,
                event_time=datetime(2025, 1, 15, 11, 0, 0),
                order_code="A001",
                order_name="头孢曲松"
            )
        ]

        rule = AntibioticContradictionRule()
        contradictions = rule.check(primary_time, events, "J18.901")

        assert len(contradictions) == 0

    def test_antibiotic_rule_with_infection_without_antibiotic(self):
        """感染类诊断 + 无抗生素 = 触发 WARNING"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = []

        rule = AntibioticContradictionRule()
        contradictions = rule.check(primary_time, events, "J18.901")

        assert len(contradictions) == 1
        assert contradictions[0].severity == "WARNING"
        assert "感染" in contradictions[0].description

    def test_antibiotic_rule_with_non_infection(self):
        """非感染类诊断 + 无抗生素 = 无矛盾"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = []

        rule = AntibioticContradictionRule()
        contradictions = rule.check(primary_time, events, "K35.901")

        assert len(contradictions) == 0

    def test_lab_order_rule_with_missing_lab(self):
        """急性阑尾炎 + 3日内未开血常规 = 触发 WARNING"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = []  # 没有检验开单

        rule = LabOrderContradictionRule()
        contradictions = rule.check(primary_time, events, "K35.901")

        assert len(contradictions) == 1
        assert contradictions[0].severity == "WARNING"
        assert "LAB001" in contradictions[0].description or "未开" in contradictions[0].description

    def test_lab_order_rule_with_ordered_lab(self):
        """急性阑尾炎 + 3日内开了全部应开检验 = 无矛盾"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = [
            TimelineEvent(
                event_type=EventType.LAB_ORDER,
                event_time=datetime(2025, 1, 16, 9, 0, 0),
                lab_code="LAB001",
                lab_name="血常规"
            ),
            TimelineEvent(
                event_type=EventType.LAB_ORDER,
                event_time=datetime(2025, 1, 16, 9, 0, 0),
                lab_code="LAB002",
                lab_name="CRP"
            ),
            TimelineEvent(
                event_type=EventType.LAB_ORDER,
                event_time=datetime(2025, 1, 16, 9, 0, 0),
                lab_code="LAB003",
                lab_name="腹部超声"
            )
        ]

        rule = LabOrderContradictionRule()
        contradictions = rule.check(primary_time, events, "K35.901")

        assert len(contradictions) == 0

    def test_surgery_rule_with_missing_surgery(self):
        """胆结石 + 住院10日未手术 = 触发 INFO"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = []  # 没有手术

        rule = SurgeryContradictionRule()
        contradictions = rule.check(primary_time, events, "K80.001")

        assert len(contradictions) == 1
        assert contradictions[0].severity == "INFO"

    def test_surgery_rule_with_performed_surgery(self):
        """胆结石 + 住院期间做了胆囊切除术 = 无矛盾"""
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = [
            TimelineEvent(
                event_type=EventType.SURGERY_START,
                event_time=datetime(2025, 1, 20, 14, 0, 0),
                surgery_code="SURG002",
                surgery_name="腹腔镜胆囊切除术"
            ),
            TimelineEvent(
                event_type=EventType.SURGERY_START,
                event_time=datetime(2025, 1, 21, 10, 0, 0),
                surgery_code="SURG003",
                surgery_name="EST"
            )
        ]

        rule = SurgeryContradictionRule()
        contradictions = rule.check(primary_time, events, "K80.001")

        assert len(contradictions) == 0

    def test_timeline_validator_registers_builtin_rules(self):
        """测试调度器注册了内置规则"""
        validator = TimelineValidator()

        assert len(validator.rules) == 3
        assert any(isinstance(r, AntibioticContradictionRule) for r in validator.rules)
        assert any(isinstance(r, LabOrderContradictionRule) for r in validator.rules)
        assert any(isinstance(r, SurgeryContradictionRule) for r in validator.rules)

    def test_timeline_validator_validate(self):
        """测试调度器汇总矛盾"""
        validator = TimelineValidator()
        primary_time = datetime(2025, 1, 15, 10, 30, 0)
        events = []
        contradictions = validator.validate(primary_time, "J18.901", events)

        # 应该触发 AntibioticContradictionRule 的 WARNING
        assert len(contradictions) >= 1
        assert any(c.severity == "WARNING" for c in contradictions)

    def test_event_type_enum_values(self):
        """测试事件类型枚举值"""
        assert EventType.DIAGNOSIS_ADMISSION.value == "DIAGNOSIS_ADMISSION"
        assert EventType.ORDER_ANTIBIOTIC.value == "ORDER_ANTIBIOTIC"
        assert EventType.LAB_ORDER.value == "LAB_ORDER"
        assert EventType.SURGERY_START.value == "SURGERY_START"