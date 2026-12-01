"""Tests for AI-Driven Interactive Code Assistant & Debugger."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.analyzer import CodeAnalyzer
from src.assistant import CodeLearningAssistant
from src.prompts import PromptBuilder


def test_detects_missing_colon_syntax_error():
    analyzer = CodeAnalyzer()
    code = "def greet(name)\n    print(name)\n"
    result = analyzer.analyze(code)

    assert not result.is_valid_syntax
    assert len(result.issues) == 1
    assert result.issues[0].category == "SyntaxError"
    assert result.issues[0].line == 1
    assert "colon" in result.issues[0].explanation.lower()


def test_detects_assignment_in_if_condition():
    analyzer = CodeAnalyzer()
    code = "x = 5\nif x = 5:\n    print('ok')\n"
    result = analyzer.analyze(code)

    assert not result.is_valid_syntax
    assert result.issues[0].category == "SyntaxError"


def test_detects_runtime_zero_division():
    analyzer = CodeAnalyzer()
    code = "def avg(items):\n    return sum(items) / len(items)\nprint(avg([]))\n"
    result = analyzer.analyze(code, run_code=True)

    assert result.is_valid_syntax
    categories = [issue.category for issue in result.issues]
    assert "ZeroDivisionError" in categories


def test_extracts_constructs_and_walkthrough():
    analyzer = CodeAnalyzer()
    code = (
        "def add_evens(nums):\n"
        "    total = 0\n"
        "    for n in nums:\n"
        "        if n % 2 == 0:\n"
        "            total += n\n"
        "    return total\n"
        "print(add_evens([2, 3, 4]))\n"
    )
    result = analyzer.analyze(code, run_code=True)

    assert result.is_valid_syntax
    assert result.functions == ["add_evens(nums)"]
    assert len(result.loops) == 1
    assert result.conditionals == 1
    assert result.execution_output == "6"
    assert any("Defines function `add_evens`" in step for step in result.line_walkthrough)


def test_assistant_offline_modes_and_prompts():
    assistant = CodeLearningAssistant(use_llm=False)

    dbg = assistant.debug_code("if True\n    print(1)\n")
    assert dbg.backend == "local-tutor"
    assert "Error Summary" in dbg.answer
    assert "Beginner Tip" in dbg.answer

    exp = assistant.explain_code("x = 10\nprint(x * 2)\n", run_code=True)
    assert exp.backend == "local-tutor"
    assert "Step-by-Step Execution Walkthrough" in exp.answer
    assert "20" in exp.answer

    qa = assistant.ask_question("How do loops work in Python?")
    assert qa.backend == "local-tutor"
    assert "Runnable Example" in qa.answer

    prompt = PromptBuilder.build_question_prompt("What is OOP?")
    assert "Learner Question" in prompt["user"]
    assert "Required Response Structure" in prompt["system"]
