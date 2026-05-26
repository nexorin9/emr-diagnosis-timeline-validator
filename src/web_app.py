"""
Web单页应用
基于 FastAPI 的病历时间线矛盾检测 Web 服务
"""
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, Request, Form, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import json

from data_parser import parse_timeline_json, validate_data_contract, TimelineData
from timeline_engine import TimelineValidator, TimelineEvent, EventType
from contradiction_output import format_contradiction_list, to_json, to_html, get_severity_color

app = FastAPI(
    title="病历时间线矛盾检测系统",
    description="用于检测病历时间线中的矛盾问题",
    version="1.0.0"
)

# 挂载静态文件目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
static_dir = os.path.join(BASE_DIR, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """
    返回上传表单页面
    """
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/validate")
async def validate_timeline(
    patient_id: str = Form(""),
    admission_times: int = Form(1),
    admission_time: str = Form(""),
    discharge_time: str = Form(""),
    primary_diagnosis_code: str = Form(""),
    primary_diagnosis_name: str = Form(""),
    primary_diagnosis_time: str = Form(""),
    events_json: str = Form("[]")
):
    """
    接收表单数据，验证并返回矛盾检测结果
    """
    try:
        # 构建 TimelineData 对象
        from datetime import datetime

        # 解析入院/出院时间
        admission_dt = _parse_datetime(admission_time) if admission_time else None
        discharge_dt = _parse_datetime(discharge_time) if discharge_time else None
        primary_diag_dt = _parse_datetime(primary_diagnosis_time) if primary_diagnosis_time else None

        timeline = TimelineData(
            patient_id=patient_id,
            admission_times=admission_times,
            admission_time=admission_dt,
            discharge_time=discharge_dt,
            primary_diagnosis_code=primary_diagnosis_code,
            primary_diagnosis_name=primary_diagnosis_name,
            primary_diagnosis_time=primary_diag_dt,
            events=[]
        )

        # 验证必填字段
        is_valid, errors = validate_data_contract(timeline)
        if not is_valid:
            return JSONResponse({
                "success": False,
                "error": "数据验证失败",
                "details": errors
            }, status_code=400)

        # 解析事件
        events_list = json.loads(events_json) if events_json else []
        timeline_events = []
        for event_data in events_list:
            event_type_str = event_data.get("event_type", "")
            try:
                event_type = EventType(event_type_str)
            except ValueError:
                continue

            event_time = _parse_datetime(event_data.get("event_time"))
            if event_time:
                timeline_event = TimelineEvent(
                    event_type=event_type,
                    event_time=event_time,
                    diagnosis_code=event_data.get("diagnosis_code"),
                    diagnosis_name=event_data.get("diagnosis_name"),
                    order_code=event_data.get("order_code"),
                    order_name=event_data.get("order_name"),
                    lab_code=event_data.get("lab_code"),
                    lab_name=event_data.get("lab_name"),
                    surgery_code=event_data.get("surgery_code"),
                    surgery_name=event_data.get("surgery_name"),
                )
                timeline_events.append(timeline_event)

        timeline.events = timeline_events

        # 执行验证
        validator = TimelineValidator()
        contradictions = validator.validate(
            primary_diagnosis_time=timeline.primary_diagnosis_time,
            primary_diagnosis_code=timeline.primary_diagnosis_code,
            events=timeline_events
        )

        # 返回结果
        return JSONResponse({
            "success": True,
            "patient_id": patient_id,
            "primary_diagnosis": f"{primary_diagnosis_code} {primary_diagnosis_name}",
            "total_contradictions": len(contradictions),
            "contradictions": [
                {
                    "type": c.contradiction_type,
                    "fields": c.field_pairs,
                    "description": c.description,
                    "severity": c.severity
                }
                for c in contradictions
            ],
            "html_report": to_html(contradictions),
            "text_report": format_contradiction_list(contradictions)
        })

    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


@app.post("/validate/json", response_class=JSONResponse)
async def validate_json(file: UploadFile = File(...)):
    """
    接收 JSON 文件进行验证
    """
    try:
        content = await file.read()
        json_data = json.loads(content.decode("utf-8"))

        # 解析时间线数据
        timeline = parse_timeline_json(json_data)

        # 验证
        is_valid, errors = validate_data_contract(timeline)
        if not is_valid:
            return JSONResponse({
                "success": False,
                "error": "数据验证失败",
                "details": errors
            }, status_code=400)

        # 转换为 TimelineEvent
        timeline_events = []
        for event in timeline.events:
            try:
                event_type = EventType(event.event_type)
            except ValueError:
                continue

            timeline_event = TimelineEvent(
                event_type=event_type,
                event_time=event.event_time,
                diagnosis_code=event.diagnosis_code,
                diagnosis_name=event.diagnosis_name,
                order_code=event.order_code,
                order_name=event.order_name,
                lab_code=event.lab_code,
                lab_name=event.lab_name,
                surgery_code=event.surgery_code,
                surgery_name=event.surgery_name,
            )
            timeline_events.append(timeline_event)

        # 执行验证
        validator = TimelineValidator()
        contradictions = validator.validate(
            primary_diagnosis_time=timeline.primary_diagnosis_time,
            primary_diagnosis_code=timeline.primary_diagnosis_code,
            events=timeline_events
        )

        return JSONResponse({
            "success": True,
            "patient_id": timeline.patient_id,
            "primary_diagnosis": f"{timeline.primary_diagnosis_code} {timeline.primary_diagnosis_name}",
            "total_contradictions": len(contradictions),
            "contradictions": [
                {
                    "type": c.contradiction_type,
                    "fields": c.field_pairs,
                    "description": c.description,
                    "severity": c.severity
                }
                for c in contradictions
            ],
            "html_report": to_html(contradictions),
            "text_report": format_contradiction_list(contradictions)
        })

    except json.JSONDecodeError:
        return JSONResponse({
            "success": False,
            "error": "无效的 JSON 格式"
        }, status_code=422)
    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


def _parse_datetime(value):
    """解析日期时间字符串"""
    from datetime import datetime

    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        formats = [
            '%Y-%m-%dT%H:%M:%S',  # ISO format from datetime-local input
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
    return None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)