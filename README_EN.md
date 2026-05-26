# EMR Diagnosis Timeline Contradiction Checker

An electronic medical record timeline contradiction detection tool that performs temporal consistency checks between diagnosis dates and test/antibiotic/surgery dates in medical records, outputting structured contradiction alert lists.

## Features

- Supports parsing desensitized JSON-formatted medical record event timelines
- Temporal rule engine checks contradictions between diagnosis dates and antibiotic/test/surgery timing
- Outputs contradiction lists with severity levels (CRITICAL/WARNING/INFO)
- Provides both Web interface and CLI usage modes

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Web Mode

```bash
cd emr-diagnosis-timeline-validator
uvicorn src.web_app:app --reload --port 8000
```

Access http://127.0.0.1:8000 to upload JSON files for validation.

### CLI Mode

```bash
python -m src.cli data/sample_timeline.json
```

## Sample Data

The project provides desensitized sample data (`data/sample_timeline.json`), including:
- Normal case: primary diagnosis of pneumonia + antibiotic orders on admission day
- Contradiction case A: primary diagnosis of pneumonia + no antibiotics on admission day (WARNING)
- Contradiction case B: primary diagnosis of appendicitis + no blood routine within 3 days (WARNING)
- Contradiction case C: primary diagnosis of gallstones + no surgery within 10 days of hospitalization (INFO)

## Project Structure

```
emr-diagnosis-timeline-validator/
├── src/
│   ├── __init__.py
│   ├── data_parser.py      # Data parsing module
│   ├── timeline_engine.py  # Temporal rule engine
│   ├── contradiction_output.py  # Contradiction output module
│   ├── web_app.py          # Web application
│   ├── cli.py              # CLI module
│   └── ...
├── data/
│   └── sample_timeline.json  # Desensitized sample data
├── tests/
│   └── ...
├── templates/
│   └── index.html
├── requirements.txt
├── config.yaml
└── README.md
```

## Severity Level Reference

| Level | Description |
|-------|-------------|
| CRITICAL | Severe contradiction, requires immediate investigation |
| WARNING | Possible issue, investigation recommended |
| INFO | Reference information, for reference only |

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
