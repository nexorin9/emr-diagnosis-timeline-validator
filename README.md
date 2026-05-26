# EMR 诊断时间线矛盾检验工具

电子病历时间线矛盾检测工具，针对病历文书中的诊断时间与检验/抗生素/手术时间进行时序一致性检验，输出结构化矛盾提示清单。

## 功能特性

- 支持解析脱敏 JSON 格式的病历事件时间线
- 时序规则引擎检验诊断时间与抗生素/检验/手术时间矛盾
- 输出含严重等级（CRITICAL/WARNING/INFO）的矛盾清单
- 提供 Web 页面和 CLI 两种使用方式

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### Web 模式

```bash
cd emr-diagnosis-timeline-validator
uvicorn src.web_app:app --reload --port 8000
```

访问 http://127.0.0.1:8000 上传 JSON 文件进行验证。

### CLI 模式

```bash
python -m src.cli data/sample_timeline.json
```

## 示例数据

项目提供脱敏样例数据（`data/sample_timeline.json`），包含：
- 正常病例：主诊断肺炎 + 入院首日有抗生素医嘱
- 矛盾病例 A：主诊断肺炎 + 入院首日无抗生素（WARNING）
- 矛盾病例 B：主诊断阑尾炎 + 3日内未开血常规（WARNING）
- 矛盾病例 C：主诊断胆结石 + 住院10日未手术（INFO）

## 项目结构

```
emr-diagnosis-timeline-validator/
├── src/
│   ├── __init__.py
│   ├── data_parser.py      # 数据解析模块
│   ├── timeline_engine.py  # 时序规则引擎
│   ├── contradiction_output.py  # 矛盾输出模块
│   ├── web_app.py          # Web 应用
│   ├── cli.py              # CLI 模块
│   └── ...
├── data/
│   └── sample_timeline.json  # 脱敏样例数据
├── tests/
│   └── ...
├── templates/
│   └── index.html
├── requirements.txt
├── config.yaml
└── README.md
```

## 严重等级说明

| 等级 | 说明 |
|------|------|
| CRITICAL | 严重矛盾，需立即核查 |
| WARNING | 可能存在问题，建议核查 |
| INFO | 参考信息，仅供参考 |

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |