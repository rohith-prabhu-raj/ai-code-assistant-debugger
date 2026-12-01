"""Interactive CLI entry point for the AI-Driven Interactive Code Assistant & Debugger."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.assistant import CodeLearningAssistant


def read_multiline_input(prompt_label: str) -> str:
    print(f"{prompt_label} (type 'END' on a new line when finished):")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "END":
            break
        lines.append(line)
    return "\n".join(lines)


def run_demo(assistant: CodeLearningAssistant) -> None:
    print("=" * 70)
    print("DEMO 1: Debugging a Beginner Syntax Error")
    print("=" * 70)
    broken_code = (
        "def check_pass(marks)\n"
        "    if marks >= 40:\n"
        "        print('Passed!')\n"
    )
    res1 = assistant.debug_code(broken_code)
    print(f"[Backend: {res1.backend}]\n{res1.answer}\n")

    print("=" * 70)
    print("DEMO 2: Step-by-Step Logic Walkthrough")
    print("=" * 70)
    sample_code = (
        "def sum_even(numbers):\n"
        "    total = 0\n"
        "    for n in numbers:\n"
        "        if n % 2 == 0:\n"
        "            total += n\n"
        "    return total\n\n"
        "print(sum_even([1, 2, 3, 4, 6]))\n"
    )
    res2 = assistant.explain_code(sample_code, run_code=True)
    print(f"[Backend: {res2.backend}]\n{res2.answer}\n")

    print("=" * 70)
    print("DEMO 3: Structured Beginner Q&A")
    print("=" * 70)
    res3 = assistant.ask_question("How does recursion work in Python?")
    print(f"[Backend: {res3.backend}]\n{res3.answer}\n")


def interactive_loop(assistant: CodeLearningAssistant) -> None:
    print("AI-Driven Interactive Code Assistant & Debugger")
    print("Type: [1] Debug Code  [2] Explain Logic  [3] Ask Question  [4] Run Demo  [q] Quit")
    while True:
        choice = input("\nSelect option > ").strip().lower()
        if choice in {"q", "quit", "exit"}:
            print("Happy coding!")
            break
        if choice == "1":
            code = read_multiline_input("Paste your Python code to debug")
            resp = assistant.debug_code(code, run_code=True)
            print(f"\n[Backend: {resp.backend}]\n{resp.answer}")
        elif choice == "2":
            code = read_multiline_input("Paste your Python code to explain")
            resp = assistant.explain_code(code, run_code=True)
            print(f"\n[Backend: {resp.backend}]\n{resp.answer}")
        elif choice == "3":
            question = input("Ask your Python question > ").strip()
            resp = assistant.ask_question(question)
            print(f"\n[Backend: {resp.backend}]\n{resp.answer}")
        elif choice == "4":
            run_demo(assistant)
        else:
            print("Invalid option. Choose 1, 2, 3, 4, or q.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI-Driven Interactive Code Assistant & Debugger"
    )
    parser.add_argument("--demo", action="store_true", help="Run built-in learning demos")
    parser.add_argument("--debug", type=Path, help="Debug a Python file")
    parser.add_argument("--explain", type=Path, help="Explain logic of a Python file")
    parser.add_argument("--ask", type=str, help="Ask a programming question")
    args = parser.parse_args()

    assistant = CodeLearningAssistant()

    if args.demo:
        run_demo(assistant)
    elif args.debug:
        code = args.debug.read_text(encoding="utf-8")
        resp = assistant.debug_code(code, run_code=True)
        print(f"[Backend: {resp.backend}]\n{resp.answer}")
    elif args.explain:
        code = args.explain.read_text(encoding="utf-8")
        resp = assistant.explain_code(code, run_code=True)
        print(f"[Backend: {resp.backend}]\n{resp.answer}")
    elif args.ask:
        resp = assistant.ask_question(args.ask)
        print(f"[Backend: {resp.backend}]\n{resp.answer}")
    else:
        interactive_loop(assistant)


if __name__ == "__main__":
    main()
