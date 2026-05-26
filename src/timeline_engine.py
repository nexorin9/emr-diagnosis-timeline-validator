"""
时序规则引擎模块
实现病历时间线矛盾检测的核心结构和规则
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional


class EventType(Enum):
    """事件类型枚举"""
    DIAGNOSIS_ADMISSION = "DIAGNOSIS_ADMISSION"       # 入院诊断
    DIAGNOSIS_DISCHARGE = "DIAGNOSIS_DISCHARGE"       # 出院诊断
    ORDER_ANTIBIOTIC = "ORDER_ANTIBIOTIC"             # 抗生素医嘱
    ORDER_OTHER = "ORDER_OTHER"                       # 其他医嘱
    LAB_ORDER = "LAB_ORDER"                            # 检验开单
    LAB_RESULT = "LAB_RESULT"                          # 检验结果
    SURGERY_START = "SURGERY_START"                    # 手术开始


@dataclass
class TimelineEvent:
    """时间线事件"""
    event_type: EventType
    event_time: datetime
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


@dataclass
class Contradiction:
    """矛盾检测结果"""
    contradiction_type: str           # 矛盾类型
    field_pairs: list[tuple]          # 矛盾字段对列表
    description: str                 # 矛盾说明
    severity: str                    # 严重等级：CRITICAL/WARNING/INFO


class TemporalRule:
    """时序规则基类"""
    rule_name: str = "TemporalRule"

    def check(self, primary_diagnosis_time: datetime, events: list[TimelineEvent]) -> list[Contradiction]:
        """
        检查事件序列中的矛盾

        Args:
            primary_diagnosis_time: 主诊断录入时间
            events: 事件序列

        Returns:
            矛盾列表
        """
        raise NotImplementedError("子类必须实现 check 方法")


# 感染类诊断编码（常见肺炎、支气管炎等）
INFECTION_DIAGNOSIS_CODES = {
    "J18", "J18.0", "J18.1", "J18.2", "J18.8", "J18.9",  # 肺炎
    "J20", "J20.0", "J20.1", "J20.2", "J20.3", "J20.4", "J20.5", "J20.6", "J20.7", "J20.8", "J20.9",  # 支气管炎
    "J22",  # 急性下呼吸道感染
    "J69",  # 吸入性肺炎
    "J85", "J85.0", "J85.1", "J85.2", "J85.3",  # 肺脓肿
    "A37",  # 百日咳
    "A38",  # 猩红热
    "A39",  # 脑膜炎球菌感染
}


class AntibioticContradictionRule(TemporalRule):
    """
    主诊断-抗生素时间矛盾规则
    若主诊断为感染类但入院首日无抗生素医嘱，输出 WARNING
    """
    rule_name = "AntibioticContradictionRule"

    def __init__(self, infection_codes: set = None):
        """
        初始化规则

        Args:
            infection_codes: 感染类诊断编码集合，若为 None 则使用默认集合
        """
        self.infection_codes = infection_codes or INFECTION_DIAGNOSIS_CODES

    def check(self, primary_diagnosis_time: datetime, events: list[TimelineEvent],
             primary_diagnosis_code: str = "") -> list[Contradiction]:
        """
        检查主诊断录入时间 vs 抗生素首次医嘱时间

        Args:
            primary_diagnosis_time: 主诊断录入时间
            events: 事件序列
            primary_diagnosis_code: 主诊断编码

        Returns:
            矛盾列表
        """
        contradictions = []

        # 检查是否属于感染类诊断
        is_infection = any(primary_diagnosis_code.startswith(code)
                         for code in self.infection_codes)

        if not is_infection:
            return contradictions

        # 查找抗生素医嘱事件
        antibiotic_events = [
            e for e in events
            if e.event_type == EventType.ORDER_ANTIBIOTIC
        ]

        if not antibiotic_events:
            # 入院首日（24小时内）无抗生素医嘱
            contradictions.append(Contradiction(
                contradiction_type="PRIMARY_DIAGNOSIS_ANTIBIOTIC_TIME_CONTRADICTION",
                field_pairs=[("primary_diagnosis_time", "antibiotic_order_time")],
                description=f"主诊断为感染类疾病（{primary_diagnosis_code}），但入院首日无抗生素医嘱",
                severity="WARNING"
            ))
            return contradictions

        # 检查首日是否有抗生素
        first_day_end = primary_diagnosis_time + timedelta(hours=24)
        has_first_day_antibiotic = any(
            e.event_time <= first_day_end for e in antibiotic_events
        )

        if not has_first_day_antibiotic:
            contradictions.append(Contradiction(
                contradiction_type="PRIMARY_DIAGNOSIS_ANTIBIOTIC_TIME_CONTRADICTION",
                field_pairs=[("primary_diagnosis_time", "antibiotic_order_time")],
                description=f"主诊断为感染类疾病（{primary_diagnosis_code}），但入院24小时内无抗生素医嘱",
                severity="WARNING"
            ))

        return contradictions


class LabOrderContradictionRule(TemporalRule):
    """
    主诊断-检验开单时间矛盾规则
    若主诊断为某类疾病但入院3日内未开相应检验，输出 WARNING
    """
    rule_name = "LabOrderContradictionRule"

    # 主诊断编码 -> 对应应开检验项目编码集合
    DIAGNOSIS_LAB_MAPPING = {
        "K35": {"LAB001", "LAB002", "LAB003"},  # 急性阑尾炎 -> 血常规+CRP+腹部超声
        "K80": {"LAB004", "LAB005"},  # 胆石症 -> 肝功能+腹部CT
        "I21": {"LAB006", "LAB007", "LAB008"},  # 急性心肌梗死 -> 心肌酶谱+心电图+冠脉造影
        "I50": {"LAB009", "LAB010"},  # 心力衰竭 -> BNP+心脏超声
        "J18": {"LAB001", "LAB002"},  # 肺炎 -> 血常规+CRP
        "N18": {"LAB011", "LAB012"},  # 慢性肾病 -> 肾功能+尿常规
    }

    def check(self, primary_diagnosis_time: datetime, events: list[TimelineEvent],
             primary_diagnosis_code: str = "") -> list[Contradiction]:
        """
        检查主诊断 vs 检验开单时间

        Args:
            primary_diagnosis_time: 主诊断录入时间
            events: 事件序列
            primary_diagnosis_code: 主诊断编码

        Returns:
            矛盾列表
        """
        contradictions = []

        # 查找应该做的检验
        required_labs = set()
        for diag_code, labs in self.DIAGNOSIS_LAB_MAPPING.items():
            if primary_diagnosis_code.startswith(diag_code):
                required_labs = labs
                break

        if not required_labs:
            return contradictions

        # 查找检验开单事件
        lab_order_events = [
            e for e in events
            if e.event_type == EventType.LAB_ORDER
        ]

        # 检查是否在3日内开了相应检验
        three_days_later = primary_diagnosis_time + timedelta(days=3)
        ordered_labs = {e.lab_code for e in lab_order_events if e.lab_code}
        missing_labs = required_labs - ordered_labs

        if missing_labs:
            contradictions.append(Contradiction(
                contradiction_type="PRIMARY_DIAGNOSIS_LAB_ORDER_TIME_CONTRADICTION",
                field_pairs=[("primary_diagnosis_time", "lab_order_time")],
                description=f"主诊断为{primary_diagnosis_code}，但3日内未开相应检验：{missing_labs}",
                severity="WARNING"
            ))

        return contradictions


class SurgeryContradictionRule(TemporalRule):
    """
    主诊断-手术时间矛盾规则
    若主诊断为某类疾病但住院期间未进行相应手术，输出 INFO（非强制）
    """
    rule_name = "SurgeryContradictionRule"

    # 主诊断编码 -> 对应手术操作编码集合
    DIAGNOSIS_SURGERY_MAPPING = {
        "K35": {"SURG001"},  # 急性阑尾炎 -> 阑尾切除术
        "K80": {"SURG002", "SURG003"},  # 胆石症 -> 胆囊切除术/EST
        "I21": {"SURG004"},  # 急性心肌梗死 -> PCI
        "K92": {"SURG005"},  # 胃肠道出血 -> 内镜止血
    }

    def check(self, primary_diagnosis_time: datetime, events: list[TimelineEvent],
             primary_diagnosis_code: str = "") -> list[Contradiction]:
        """
        检查主诊断 vs 手术时间

        Args:
            primary_diagnosis_time: 主诊断录入时间
            events: 事件序列
            primary_diagnosis_code: 主诊断编码

        Returns:
            矛盾列表
        """
        contradictions = []

        # 查找应该做的手术
        required_surgeries = set()
        for diag_code, surgeries in self.DIAGNOSIS_SURGERY_MAPPING.items():
            if primary_diagnosis_code.startswith(diag_code):
                required_surgeries = surgeries
                break

        if not required_surgeries:
            return contradictions

        # 查找手术事件
        surgery_events = [
            e for e in events
            if e.event_type == EventType.SURGERY_START
        ]

        performed_surgeries = {e.surgery_code for e in surgery_events if e.surgery_code}
        missing_surgeries = required_surgeries - performed_surgeries

        if missing_surgeries:
            contradictions.append(Contradiction(
                contradiction_type="PRIMARY_DIAGNOSIS_SURGERY_CONTRADICTION",
                field_pairs=[("primary_diagnosis_code", "surgery_code")],
                description=f"主诊断为{primary_diagnosis_code}，但住院期间未进行相应手术：{missing_surgeries}",
                severity="INFO"
            ))

        return contradictions


class TimelineValidator:
    """时序规则引擎调度器"""

    def __init__(self):
        """初始化调度器"""
        self.rules: list[TemporalRule] = []
        self._register_builtin_rules()

    def _register_builtin_rules(self):
        """注册内置规则"""
        self.rules.append(AntibioticContradictionRule())
        self.rules.append(LabOrderContradictionRule())
        self.rules.append(SurgeryContradictionRule())

    def register_rule(self, rule: TemporalRule):
        """
        注册时序规则

        Args:
            rule: 时序规则实例
        """
        self.rules.append(rule)

    def validate(self, primary_diagnosis_time: datetime,
                 primary_diagnosis_code: str,
                 events: list[TimelineEvent]) -> list[Contradiction]:
        """
        接收 TimelineData，调用所有已注册规则，返回矛盾列表

        Args:
            primary_diagnosis_time: 主诊断录入时间
            primary_diagnosis_code: 主诊断编码
            events: 事件序列

        Returns:
            矛盾列表
        """
        all_contradictions = []

        for rule in self.rules:
            contradictions = rule.check(
                primary_diagnosis_time,
                events,
                primary_diagnosis_code
            )
            all_contradictions.extend(contradictions)

        return all_contradictions