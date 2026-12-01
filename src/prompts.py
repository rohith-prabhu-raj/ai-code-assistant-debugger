"""Structured prompt templates designed for beginner programming learners."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class PromptTemplate:
    """Represents a reusable structured prompt for learner-focused assistance."""

    name: str
    system_role: str
    instructions: List[str]
    output_sections: List[str]

    def render(self, **context: Any) -> Dict[str, str]:
        """Render the system and user messages for an LLM or local tutor."""
        numbered_rules = "\n".join(
            f"{idx}. {rule}" for idx, rule in enumerate(self.instructions, start=1)
        )
        section_guide = "\n".join(f"- {section}" for section in self.output_sections)

        system_prompt = (
            f"{self.system_role}\n\n"
            f"Pedagogical Guidelines:\n{numbered_rules}\n\n"
            f"Required Response Structure:\n{section_guide}"
        )

        user_parts: List[str] = []
        if context.get("question"):
            user_parts.append(f"Learner Question:\n{context['question']}")
        if context.get("code"):
            user_parts.append(f"Python Code:\n```python\n{context['code'].rstrip()}\n```")
        if context.get("diagnostics"):
            user_parts.append(f"Static/Runtime Diagnostics:\n{context['diagnostics']}")
        if context.get("skill_level"):
            user_parts.append(f"Target Skill Level: {context['skill_level']}")

        user_prompt = "\n\n".join(user_parts)
        return {"system": system_prompt, "user": user_prompt}


class PromptBuilder:
    """Factory for creating structured learning, debugging, and logic prompts."""

    DEBUG_TEMPLATE = PromptTemplate(
        name="debug_syntax_and_runtime",
        system_role=(
            "You are a patient, beginner-friendly Python programming tutor. "
            "Your job is to diagnose errors clearly without jargon and guide the learner to the fix."
        ),
        instructions=[
            "Identify the exact line number and error type in plain English.",
            "Explain WHY Python raised the error using a simple mental model.",
            "Show the corrected code snippet with minimal changes.",
            "Give one practical tip to avoid this mistake in the future.",
        ],
        output_sections=[
            "1. Error Summary",
            "2. Why This Happened",
            "3. Step-by-Step Fix",
            "4. Corrected Code",
            "5. Beginner Tip",
        ],
    )

    EXPLAIN_LOGIC_TEMPLATE = PromptTemplate(
        name="explain_code_logic",
        system_role=(
            "You are an interactive coding mentor helping first-year CS students "
            "understand program control flow, variables, loops, and functions."
        ),
        instructions=[
            "Start with a one-sentence plain-English summary of what the code does.",
            "Break down the execution step-by-step in the order Python runs it.",
            "Highlight key variables, conditions, and loop iterations.",
            "Mention one edge case or improvement idea for deeper learning.",
        ],
        output_sections=[
            "1. Big Picture Summary",
            "2. Detected Building Blocks",
            "3. Step-by-Step Execution Walkthrough",
            "4. Edge Cases & Practice Check",
        ],
    )

    QUESTION_TEMPLATE = PromptTemplate(
        name="answer_coding_question",
        system_role=(
            "You are a Peer Learning Facilitator explaining Python concepts step-by-step "
            "to students who are building problem-solving confidence."
        ),
        instructions=[
            "Define the concept simply using a real-world analogy if helpful.",
            "Provide a small, runnable Python example with inline comments.",
            "Break the example down into numbered steps.",
            "End with a quick self-check exercise.",
        ],
        output_sections=[
            "1. Concept in Simple Words",
            "2. Step-by-Step Explanation",
            "3. Runnable Example",
            "4. Try It Yourself",
        ],
    )

    @classmethod
    def build_debug_prompt(
        cls,
        code: str,
        diagnostics: str = "",
        skill_level: str = "beginner",
    ) -> Dict[str, str]:
        """Build a structured debugging prompt from code and analyzer diagnostics."""
        return cls.DEBUG_TEMPLATE.render(
            code=code,
            diagnostics=diagnostics or "No static summary provided.",
            skill_level=skill_level,
        )

    @classmethod
    def build_logic_prompt(
        cls,
        code: str,
        diagnostics: str = "",
        skill_level: str = "beginner",
    ) -> Dict[str, str]:
        """Build a structured logic-explanation prompt for a Python snippet."""
        return cls.EXPLAIN_LOGIC_TEMPLATE.render(
            code=code,
            diagnostics=diagnostics,
            skill_level=skill_level,
        )

    @classmethod
    def build_question_prompt(
        cls,
        question: str,
        skill_level: str = "beginner",
    ) -> Dict[str, str]:
        """Build a structured Q&A prompt for a conceptual programming question."""
        return cls.QUESTION_TEMPLATE.render(
            question=question,
            skill_level=skill_level,
        )
