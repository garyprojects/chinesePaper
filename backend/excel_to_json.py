"""Excel to JSON style profile converter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook

from schemas.style_profile import StyleProfile, StyleProfileWrapper


def validate_style_profile(data: dict) -> tuple[bool, StyleProfile | None, str]:
    """Validate style profile data (inline to avoid circular import)."""
    try:
        if "style_profile" in data:
            wrapper = StyleProfileWrapper.model_validate(data)
            profile = wrapper.style_profile
        else:
            profile = StyleProfile.model_validate(data)
        return True, profile, ""
    except Exception as e:
        return False, None, f"Validation error: {str(e)}"


def excel_to_json(
    excel_path: Path | str,
    output_path: Path | str | None = None,
) -> dict[str, Any]:
    """Convert Excel style profile to normalized JSON.

    Expected Excel structure (adapt as needed):
    - Sheet "Profile": metadata (id, name, version, etc.)
    - Sheet "QuestionTypes": question type definitions
    - Sheet "Distribution": question distribution rules
    - Sheet "Templates": question/answer templates
    - Sheet "Examples": few-shot examples per type

    Args:
        excel_path: Path to Excel file
        output_path: Optional path to save JSON output

    Returns:
        Normalized style profile dictionary

    Raises:
        FileNotFoundError: If Excel file doesn't exist
        ValueError: If Excel structure is invalid
    """
    excel_path = Path(excel_path)
    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    wb = load_workbook(excel_path, data_only=True)
    profile_data: dict[str, Any] = {"style_profile": {}}

    # Try to read Profile sheet for metadata
    if "Profile" in wb.sheetnames:
        df_profile = pd.read_excel(excel_path, sheet_name="Profile")
        for _, row in df_profile.iterrows():
            key = str(row.iloc[0]).strip()
            value = row.iloc[1] if len(row) > 1 else None
            if pd.notna(value):
                profile_data["style_profile"][key] = value

    # Try to read QuestionTypes sheet
    if "QuestionTypes" in wb.sheetnames:
        df_types = pd.read_excel(excel_path, sheet_name="QuestionTypes")
        types_list = df_types.iloc[:, 0].dropna().astype(str).tolist()
        profile_data["style_profile"]["question_types"] = types_list

    # Try to read Distribution sheet
    if "Distribution" in wb.sheetnames:
        df_dist = pd.read_excel(excel_path, sheet_name="Distribution")
        distribution = []
        for _, row in df_dist.iterrows():
            dist_item = {
                "type": str(row.iloc[0]),
                "marks": int(row.iloc[1]) if pd.notna(row.iloc[1]) else 1,
            }
            if len(row) > 2 and pd.notna(row.iloc[2]):
                dist_item["notes"] = str(row.iloc[2])
            distribution.append(dist_item)
        if "question_blueprint" not in profile_data["style_profile"]:
            profile_data["style_profile"]["question_blueprint"] = {}
        profile_data["style_profile"]["question_blueprint"]["distribution"] = distribution

    # Try to read Templates sheet
    if "Templates" in wb.sheetnames:
        df_templates = pd.read_excel(excel_path, sheet_name="Templates")
        templates = {}
        for _, row in df_templates.iterrows():
            template_name = str(row.iloc[0]).strip()
            template_question = str(row.iloc[1]) if len(row) > 1 and pd.notna(row.iloc[1]) else ""
            template_answer = str(row.iloc[2]) if len(row) > 2 and pd.notna(row.iloc[2]) else ""
            templates[template_name] = {
                "question": template_question,
                "answer": template_answer,
            }
        profile_data["style_profile"]["templates"] = templates

    # Try to read Examples sheet (for few-shot examples)
    examples_data = {}
    if "Examples" in wb.sheetnames:
        df_examples = pd.read_excel(excel_path, sheet_name="Examples")
        current_type = None
        for _, row in df_examples.iterrows():
            if pd.notna(row.iloc[0]):
                current_type = str(row.iloc[0]).strip()
                examples_data[current_type] = []
            if current_type and len(row) > 1 and pd.notna(row.iloc[1]):
                example = {
                    "question": str(row.iloc[1]),
                    "answer": str(row.iloc[2]) if len(row) > 2 and pd.notna(row.iloc[2]) else "",
                }
                examples_data[current_type].append(example)

    # Validate the converted profile
    is_valid, validated_profile, error_msg = validate_style_profile(profile_data)
    if not is_valid:
        raise ValueError(f"Converted profile failed validation: {error_msg}")

    # Save to output path if provided
    if output_path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(profile_data, f, ensure_ascii=False, indent=2)

    return profile_data


def extract_few_shot_examples(
    excel_path: Path | str,
    output_dir: Path | str | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Extract few-shot examples from Excel and save per question type.

    Args:
        excel_path: Path to Excel file
        output_dir: Optional directory to save example JSON files

    Returns:
        Dictionary mapping question type to list of examples
    """
    excel_path = Path(excel_path)
    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    wb = load_workbook(excel_path, data_only=True)
    examples_data: dict[str, list[dict[str, str]]] = {}

    if "Examples" in wb.sheetnames:
        df_examples = pd.read_excel(excel_path, sheet_name="Examples")
        current_type = None
        for _, row in df_examples.iterrows():
            if pd.notna(row.iloc[0]):
                current_type = str(row.iloc[0]).strip()
                examples_data[current_type] = []
            if current_type and len(row) > 1 and pd.notna(row.iloc[1]):
                example = {
                    "question": str(row.iloc[1]),
                    "answer": str(row.iloc[2]) if len(row) > 2 and pd.notna(row.iloc[2]) else "",
                }
                examples_data[current_type].append(example)

    # Save examples to individual files if output_dir provided
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        for qtype, examples in examples_data.items():
            # Sanitize filename
            safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in qtype)
            example_file = output_dir / f"{safe_name}.json"
            with example_file.open("w", encoding="utf-8") as f:
                json.dump(examples, f, ensure_ascii=False, indent=2)

    return examples_data
