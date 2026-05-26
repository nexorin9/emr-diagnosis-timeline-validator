"""
CLI 模块
支持本地 JSON 文件直接验证，输出矛盾清单到控制台
"""
import argparse
import json
import sys
from pathlib import Path
from src.data_parser import parse_timeline_json, validate_data_contract
from src.timeline_engine import TimelineValidator, EventType, TimelineEvent
from src.contradiction_output import format_contradiction_list


def validate_file(json_path: str, verbose: bool = False, output_file: str = None, strict: bool = False) -> int:
    """
    读取本地 JSON 文件，调用 TimelineValidator 验证

    Args:
        json_path: JSON 文件路径
        verbose: 是否输出详细信息
        output_file: 输出文件路径（可选）
        strict: 是否启用严格模式

    Returns:
        矛盾数量
    """
    try:
        # 解析 JSON 文件
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        timeline = parse_timeline_json(data)

        # 验证必填字段
        is_valid, errors = validate_data_contract(timeline, strict=strict)
        if not is_valid:
            if strict:
                print(f"数据验证失败 (严格模式):", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
                return -1
            else:
                print(f"警告 - 数据不完整:", file=sys.stderr)
                for err in errors:
                    print(f"  - {err}", file=sys.stderr)
                print("继续验证...\n", file=sys.stderr)

        # 转换事件
        events = []
        for e in timeline.events:
            event_type_str = e.event_type.upper().replace('-', '_')
            try:
                event_type = EventType[event_type_str]
            except KeyError:
                # 跳过未知事件类型
                continue

            event = TimelineEvent(
                event_type=event_type,
                event_time=e.event_time,
                diagnosis_code=e.diagnosis_code,
                diagnosis_name=e.diagnosis_name,
                order_code=e.order_code,
                order_name=e.order_name,
                lab_code=e.lab_code,
                lab_name=e.lab_name,
                surgery_code=e.surgery_code,
                surgery_name=e.surgery_name
            )
            events.append(event)

        # 调用时序规则引擎
        validator = TimelineValidator()
        contradictions = validator.validate(
            primary_diagnosis_time=timeline.primary_diagnosis_time,
            primary_diagnosis_code=timeline.primary_diagnosis_code,
            events=events
        )

        # 输出报告
        if verbose:
            print(f"患者ID: {timeline.patient_id}", file=sys.stderr)
            print(f"住院次数: {timeline.admission_times}", file=sys.stderr)
            print(f"入院时间: {timeline.admission_time}", file=sys.stderr)
            print(f"主诊断: {timeline.primary_diagnosis_code} - {timeline.primary_diagnosis_name}", file=sys.stderr)
            print(f"主诊断录入时间: {timeline.primary_diagnosis_time}", file=sys.stderr)
            print(f"事件数量: {len(events)}", file=sys.stderr)
            print(f"矛盾数量: {len(contradictions)}", file=sys.stderr)
            print("-" * 50, file=sys.stderr)

        report = format_contradiction_list(contradictions)

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(_generate_html_report(timeline, contradictions))
            print(f"HTML 报告已保存至: {output_file}")
        else:
            print(report)

        return len(contradictions)

    except FileNotFoundError:
        print(f"错误: 文件不存在 - {json_path}", file=sys.stderr)
        return -1
    except json.JSONDecodeError as e:
        print(f"错误: JSON 解析失败 - {e}", file=sys.stderr)
        return -1
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return -1


def _generate_html_report(timeline, contradictions: list) -> str:
    """生成 HTML 报告"""
    from src.contradiction_output import get_severity_color

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>病历时间线矛盾检测报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        .header {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
        .patient-info {{ display: grid; grid-template-columns: 120px 1fr; gap: 8px; }}
        .patient-info dt {{ font-weight: bold; }}
        .contradiction {{ border-left: 4px solid; padding: 12px; margin: 10px 0; background: #fff; }}
        .severity-badge {{ display: inline-block; padding: 4px 12px; color: white; border-radius: 4px; font-size: 14px; }}
        .description {{ margin-top: 8px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>病历时间线矛盾检测报告</h1>
        <dl class="patient-info">
            <dt>患者ID:</dt><dd>{timeline.patient_id}</dd>
            <dt>住院次数:</dt><dd>{timeline.admission_times}</dd>
            <dt>入院时间:</dt><dd>{timeline.admission_time}</dd>
            <dt>主诊断:</dt><dd>{timeline.primary_diagnosis_code} - {timeline.primary_diagnosis_name}</dd>
            <dt>主诊断录入时间:</dt><dd>{timeline.primary_diagnosis_time}</dd>
        </dl>
    </div>
    <h2>检测结果: {len(contradictions)} 个矛盾</h2>
"""

    for c in contradictions:
        color = get_severity_color(c.severity)
        severity_label = {"CRITICAL": "严重", "WARNING": "警告", "INFO": "参考"}.get(c.severity, c.severity)
        html += f"""
    <div class="contradiction" style="border-color: {color};">
        <span class="severity-badge" style="background-color: {color};">{severity_label}</span>
        <div class="description">{c.description}</div>
    </div>
"""

    html += """
</body>
</html>"""
    return html


def main():
    """CLI 主入口"""
    parser = argparse.ArgumentParser(
        description='病历时间线矛盾检测工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m src.cli validate data/sample_timeline.json
  python -m src.cli validate data/sample_timeline.json --verbose
  python -m src.cli validate data/sample_timeline.json --verbose --output report.html
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='子命令')

    # validate 子命令
    validate_parser = subparsers.add_parser('validate', help='验证病历时间线 JSON 文件')
    validate_parser.add_argument('json_file', help='JSON 文件路径')
    validate_parser.add_argument('--verbose', '-v', action='store_true', help='输出详细信息')
    validate_parser.add_argument('--output', '-o', help='输出 HTML 报告文件路径')
    validate_parser.add_argument('--strict', '-s', action='store_true', help='严格模式：数据不完整时拒绝验证')

    args = parser.parse_args()

    if args.command == 'validate':
        contradiction_count = validate_file(
            args.json_file,
            verbose=args.verbose,
            output_file=args.output,
            strict=args.strict
        )
        sys.exit(0 if contradiction_count >= 0 else 1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()