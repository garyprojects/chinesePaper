# Few-Shot Examples

This directory stores few-shot examples for each question type, extracted from Excel files or manually curated.

## Structure

Each question type should have its own JSON file named after the type (sanitized for filesystem):
- `內容理解（直接取材）.json` → `內容理解_直接取材.json` (or similar sanitized name)
- `指代_虛詞用法.json`
- `詞語解釋.json`
- etc.

Each JSON file contains an array of example objects:
```json
[
  {
    "question": "問題 1：從文中哪裡可見...？",
    "answer": "「...」可見...。[1]"
  },
  ...
]
```

## Usage

Examples are loaded during Q&A generation to provide few-shot context to the LLM prompt.
