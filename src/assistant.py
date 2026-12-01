"""Core AI-Driven Interactive Code Assistant & Debugger logic."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Dict, List, Optional

import requests

from .analyzer import AnalysisResult, CodeAnalyzer
from .prompts import PromptBuilder


@dataclass
class AssistantResponse:
    """Structured response returned by the learning assistant."""

    mode: str  # "debug" | "explain" | "question"
    backend: str  # "openai" | "local-tutor"
    prompt: Dict[str, str]
    answer: str
    analysis: Optional[AnalysisResult] = None


class OpenAIChatClient:
    """Lightweight OpenAI Chat Completions client using `requests`."""

    API_URL = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "").strip()
        self.model = model

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def generate(self, prompt: Dict[str, str], timeout: int = 20) -> str:
        """Send structured system + user prompts to the OpenAI API."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]},
            ],
        }
        response = requests.post(self.API_URL, headers=headers, json=payload, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


class CodeLearningAssistant:
    """Interactive Python learning assistant combining structured prompts, AST analysis, and LLM/local tutoring."""

    _CONCEPT_KNOWLEDGE_BASE: Dict[str, Dict[str, str]] = {
        "loop": {
            "concept": "Loops let you repeat a block of code automatically without copying and pasting it.",
            "steps": (
                "1. Decide what you want to repeat.\n"
                "2. Use a `for` loop when you know the items or count (`for i in range(5):`).\n"
                "3. Use a `while` loop when you want to repeat until a condition becomes False."
            ),
            "example": (
                "numbers = [10, 20, 30]\n"
                "total = 0\n"
                "for num in numbers:  # visit each element one by one\n"
                "    total += num\n"
                "print('Sum:', total)"
            ),
            "practice": "Modify the loop to print only numbers greater than 15.",
        },
        "function": {
            "concept": "A function is a reusable mini-program with a name that takes inputs (parameters) and can return a result.",
            "steps": (
                "1. Start with `def function_name(parameters):`.\n"
                "2. Indent the body by 4 spaces.\n"
                "3. Use `return` to send the computed result back to the caller."
            ),
            "example": (
                "def calculate_average(a, b):\n"
                "    return (a + b) / 2\n\n"
                "result = calculate_average(80, 90)\n"
                "print('Average:', result)"
            ),
            "practice": "Update `calculate_average` so it accepts a list of numbers.",
        },
        "recursion": {
            "concept": "Recursion is when a function solves a problem by calling itself on a smaller version of the same problem.",
            "steps": (
                "1. Always write a **base case** first so the function knows when to stop.\n"
                "2. Write the **recursive case** that moves closer to the base case.\n"
                "3. Combine the returned result."
            ),
            "example": (
                "def factorial(n):\n"
                "    if n <= 1:  # base case\n"
                "        return 1\n"
                "    return n * factorial(n - 1)  # recursive step\n\n"
                "print(factorial(5))  # 120"
            ),
            "practice": "Trace `factorial(3)` on paper to see each call waiting on the stack.",
        },
        "list": {
            "concept": "A Python list is an ordered, changeable collection of items stored inside square brackets `[]`.",
            "steps": (
                "1. Create a list using `items = ['a', 'b', 'c']`.\n"
                "2. Access elements starting at index `0` (`items[0]`).\n"
                "3. Add items with `.append()` or loop through items with `for item in items:`."
            ),
            "example": (
                "scores = [75, 88, 92]\n"
                "scores.append(95)\n"
                "print('Highest score:', max(scores))"
            ),
            "practice": "Try printing the last item using negative indexing (`scores[-1]`).",
        },
        "dictionary": {
            "concept": "A dictionary stores data as `key: value` pairs, like a real dictionary mapping a word to its meaning.",
            "steps": (
                "1. Create one using curly braces: `student = {'name': 'Rohith', 'cgpa': 8.5}`.\n"
                "2. Look up safely with `student.get('name')`.\n"
                "3. Update or add keys with `student['branch'] = 'CSE'`."
            ),
            "example": (
                "marks = {'Python': 92, 'DBMS': 88}\n"
                "for subject, score in marks.items():\n"
                "    print(subject, '->', score)"
            ),
            "practice": "Check how `marks.get('AI', 0)` avoids a `KeyError`.",
        },
        "syntax": {
            "concept": "A SyntaxError means Python could not understand the grammar of your code before running it.",
            "steps": (
                "1. Look at the line number shown in the traceback (and the line just above it).\n"
                "2. Check for missing colons `:` after `if`, `for`, `while`, or `def`.\n"
                "3. Verify matching parentheses `()`, quotes, and `==` vs `=`."
            ),
            "example": (
                "# Wrong: if score = 90\n"
                "score = 90\n"
                "if score == 90:\n"
                "    print('Great job!')"
            ),
            "practice": "Intentionally omit a colon in a small `if` block to read Python's error message.",
        },
    }

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        use_llm: bool = True,
    ) -> None:
        self.analyzer = CodeAnalyzer()
        self.llm_client = OpenAIChatClient(api_key=api_key, model=model) if use_llm else None

    def debug_code(
        self,
        code: str,
        run_code: bool = True,
        skill_level: str = "beginner",
    ) -> AssistantResponse:
        """Analyze code for syntax/runtime bugs and return a step-by-step debugging guide."""
        analysis = self.analyzer.analyze(code, run_code=run_code)
        prompt = PromptBuilder.build_debug_prompt(
            code=code,
            diagnostics=analysis.format_diagnostics(),
            skill_level=skill_level,
        )
        answer, backend = self._generate_with_fallback(
            prompt, lambda: self._local_debug_explanation(code, analysis)
        )
        return AssistantResponse(
            mode="debug",
            backend=backend,
            prompt=prompt,
            answer=answer,
            analysis=analysis,
        )

    def explain_code(
        self,
        code: str,
        run_code: bool = False,
        skill_level: str = "beginner",
    ) -> AssistantResponse:
        """Explain programming logic step-by-step for a valid Python snippet."""
        analysis = self.analyzer.analyze(code, run_code=run_code)
        prompt = PromptBuilder.build_logic_prompt(
            code=code,
            diagnostics=analysis.format_diagnostics(),
            skill_level=skill_level,
        )
        answer, backend = self._generate_with_fallback(
            prompt, lambda: self._local_logic_explanation(analysis)
        )
        return AssistantResponse(
            mode="explain",
            backend=backend,
            prompt=prompt,
            answer=answer,
            analysis=analysis,
        )

    def ask_question(
        self,
        question: str,
        skill_level: str = "beginner",
    ) -> AssistantResponse:
        """Turn a learner's programming question into a structured step-by-step explanation."""
        prompt = PromptBuilder.build_question_prompt(question=question, skill_level=skill_level)
        answer, backend = self._generate_with_fallback(
            prompt, lambda: self._local_question_explanation(question)
        )
        return AssistantResponse(
            mode="question",
            backend=backend,
            prompt=prompt,
            answer=answer,
            analysis=None,
        )

    def _generate_with_fallback(self, prompt: Dict[str, str], local_fn) -> tuple[str, str]:
        if self.llm_client and self.llm_client.is_configured:
            try:
                return self.llm_client.generate(prompt), "openai"
            except Exception:
                pass
        return local_fn(), "local-tutor"

    def _local_debug_explanation(self, code: str, analysis: AnalysisResult) -> str:
        if not analysis.issues:
            out = analysis.execution_output or "(no console output)"
            return (
                "### 1. Error Summary\n"
                "No syntax or runtime errors were detected!\n\n"
                "### 2. Execution Result\n"
                f"Output:\n```text\n{out}\n```\n\n"
                "### 3. Logic Snapshot\n"
                + ("\n".join(f"- {step}" for step in analysis.line_walkthrough) or "- Code parsed cleanly.")
            )

        sections: List[str] = ["### 1. Error Summary"]
        for issue in analysis.issues:
            loc = f"Line {issue.line}" if issue.line else "General"
            sections.append(f"- **{issue.category}** at **{loc}**: `{issue.message}`")
            if issue.code_line:
                sections.append(f"  - Offending line: `{issue.code_line.strip()}`")

        primary = analysis.issues[0]
        sections.extend(
            [
                "\n### 2. Why This Happened",
                primary.explanation,
                "\n### 3. Step-by-Step Fix",
                f"1. Go to line {primary.line or 1}.\n2. {primary.suggestion}\n3. Re-run the script to verify the output.",
                "\n### 4. Beginner Tip",
                "Read Python tracebacks from bottom to top: the last line tells you the error type, and the line numbers show where Python got stuck.",
            ]
        )
        return "\n".join(sections)

    def _local_logic_explanation(self, analysis: AnalysisResult) -> str:
        if not analysis.is_valid_syntax:
            return self._local_debug_explanation("", analysis)

        parts: List[str] = []
        if analysis.functions:
            parts.append(f"defines function(s) {', '.join(analysis.functions)}")
        if analysis.loops:
            parts.append(f"uses {len(analysis.loops)} loop(s)")
        if analysis.conditionals:
            parts.append(f"evaluates {analysis.conditionals} conditional branch(es)")
        summary = (
            "This script " + ", ".join(parts) + "."
            if parts
            else "This script runs straight-line Python statements from top to bottom."
        )

        blocks = [
            f"- **Functions**: {', '.join(analysis.functions) or 'None'}",
            f"- **Loops**: {', '.join(analysis.loops) or 'None'}",
            f"- **Conditionals**: {analysis.conditionals}",
            f"- **Variables**: {', '.join(analysis.variables) or 'None'}",
        ]
        walkthrough = "\n".join(
            f"{idx}. {step.strip()}" for idx, step in enumerate(analysis.line_walkthrough, start=1)
        ) or "1. No executable statements found."

        output_block = (
            f"\n\n### Execution Output\n```text\n{analysis.execution_output}\n```"
            if analysis.execution_output
            else ""
        )

        return (
            f"### 1. Big Picture Summary\n{summary}\n\n"
            f"### 2. Detected Building Blocks\n" + "\n".join(blocks) + "\n\n"
            f"### 3. Step-by-Step Execution Walkthrough\n{walkthrough}"
            f"{output_block}\n\n"
            "### 4. Edge Cases & Practice Check\n"
            "Try tracing the code with empty inputs, zero, or negative values to make sure every branch behaves as expected."
        )

    def _local_question_explanation(self, question: str) -> str:
        q_lower = question.lower()
        keyword_map = {
            "for": "loop",
            "while": "loop",
            "loop": "loop",
            "def": "function",
            "function": "function",
            "recurs": "recursion",
            "list": "list",
            "array": "list",
            "dict": "dictionary",
            "dictionary": "dictionary",
            "syntax": "syntax",
            "colon": "syntax",
            "indent": "syntax",
        }
        topic = None
        for kw, mapped in keyword_map.items():
            if kw in q_lower:
                topic = mapped
                break

        if topic and topic in self._CONCEPT_KNOWLEDGE_BASE:
            entry = self._CONCEPT_KNOWLEDGE_BASE[topic]
            return (
                f"### 1. Concept in Simple Words\n{entry['concept']}\n\n"
                f"### 2. Step-by-Step Explanation\n{entry['steps']}\n\n"
                f"### 3. Runnable Example\n```python\n{entry['example']}\n```\n\n"
                f"### 4. Try It Yourself\n{entry['practice']}"
            )

        return (
            "### 1. Concept in Simple Words\n"
            f"Your question (`{question}`) can be solved by breaking the problem into inputs, processing rules, and expected outputs.\n\n"
            "### 2. Step-by-Step Explanation\n"
            "1. Identify what data goes into your program (variables/inputs).\n"
            "2. Decide what decisions (`if/else`) or repetitions (`for/while`) transform that data.\n"
            "3. Print or `return` the final output and test with a tiny example.\n\n"
            "### 3. Runnable Example\n"
            "```python\n"
            "def solve_step_by_step(items):\n"
            "    # Step 1: Start with an empty result\n"
            "    result = []\n"
            "    # Step 2: Process each item\n"
            "    for item in items:\n"
            "        result.append(item * 2)\n"
            "    # Step 3: Return output\n"
            "    return result\n\n"
            "print(solve_step_by_step([1, 2, 3]))\n"
            "```\n\n"
            "### 4. Try It Yourself\n"
            "Set `OPENAI_API_KEY` to get deep LLM-generated explanations for any custom topic, or ask about loops, functions, lists, dictionaries, recursion, or syntax errors!"
        )
