"""AST-based Python syntax checker, logic structure extractor, and safe runtime diagnostics."""

from __future__ import annotations

import ast
import contextlib
import io
import re
import traceback
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class CodeIssue:
    """Represents a syntax, logic, or runtime issue found in learner code."""

    category: str  # "SyntaxError", "IndentationError", "RuntimeError", "LogicHint"
    line: Optional[int]
    message: str
    explanation: str
    suggestion: str
    code_line: str = ""


@dataclass
class AnalysisResult:
    """Complete static and optional runtime analysis of a Python snippet."""

    is_valid_syntax: bool
    issues: List[CodeIssue] = field(default_factory=list)
    functions: List[str] = field(default_factory=list)
    loops: List[str] = field(default_factory=list)
    conditionals: int = 0
    variables: List[str] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    execution_output: str = ""
    line_walkthrough: List[str] = field(default_factory=list)

    def format_diagnostics(self) -> str:
        """Render analysis details as a concise diagnostic summary."""
        lines: List[str] = [f"Valid Syntax: {self.is_valid_syntax}"]
        if self.functions:
            lines.append(f"Functions: {', '.join(self.functions)}")
        if self.loops:
            lines.append(f"Loops: {', '.join(self.loops)}")
        if self.conditionals:
            lines.append(f"Conditionals (if/elif): {self.conditionals}")
        if self.variables:
            lines.append(f"Variables assigned: {', '.join(self.variables)}")
        if self.issues:
            lines.append("Detected Issues:")
            for issue in self.issues:
                loc = f"Line {issue.line}" if issue.line else "General"
                lines.append(f"  - [{issue.category}] {loc}: {issue.message}")
        return "\n".join(lines)


class CodeAnalyzer:
    """Analyzes Python code for beginner syntax errors, runtime bugs, and control flow."""

    _BLOCK_HEADERS = ("def ", "if ", "elif ", "else", "for ", "while ", "try", "except", "class ")

    def analyze(self, code: str, run_code: bool = False) -> AnalysisResult:
        """Parse Python code with AST, diagnose issues, and optionally run safely."""
        source_lines = code.splitlines()
        try:
            tree = ast.parse(code)
        except IndentationError as exc:
            issue = self._diagnose_indentation_error(exc, source_lines)
            return AnalysisResult(is_valid_syntax=False, issues=[issue])
        except SyntaxError as exc:
            issue = self._diagnose_syntax_error(exc, source_lines)
            return AnalysisResult(is_valid_syntax=False, issues=[issue])

        result = AnalysisResult(is_valid_syntax=True)
        self._extract_constructs(tree, result)
        result.line_walkthrough = self._build_line_walkthrough(tree, source_lines)
        result.issues.extend(self._check_common_pitfalls(tree, source_lines))

        if run_code:
            self._run_safely(code, source_lines, result)

        return result

    def _get_line(self, source_lines: List[str], lineno: Optional[int]) -> str:
        if lineno and 1 <= lineno <= len(source_lines):
            return source_lines[lineno - 1]
        return ""

    def _diagnose_indentation_error(
        self, exc: IndentationError, source_lines: List[str]
    ) -> CodeIssue:
        line_text = self._get_line(source_lines, exc.lineno)
        return CodeIssue(
            category="IndentationError",
            line=exc.lineno,
            message=exc.msg or "Unexpected or missing indentation",
            explanation=(
                "Python uses spaces (usually 4 spaces per level) to group statements inside "
                "functions, loops, and if-blocks. A line here is either missing indentation "
                "or indented inconsistently."
            ),
            suggestion=(
                "Align all statements inside the same block with 4 consistent spaces, "
                "and avoid mixing tabs and spaces."
            ),
            code_line=line_text,
        )

    def _diagnose_syntax_error(
        self, exc: SyntaxError, source_lines: List[str]
    ) -> CodeIssue:
        line_no = exc.lineno
        line_text = self._get_line(source_lines, line_no)
        stripped = line_text.strip()
        prev_stripped = self._get_line(source_lines, (line_no or 1) - 1).strip()

        explanation = (
            "Python could not understand the structure of this line before running the program."
        )
        suggestion = "Check punctuation such as colons (:), parentheses (), quotes, and operators."

        if any(stripped.startswith(h) for h in self._BLOCK_HEADERS) and not stripped.endswith(":"):
            explanation = (
                "Compound statements like `if`, `for`, `while`, `def`, and `else` must end with a "
                "colon `:` to tell Python that an indented block follows."
            )
            suggestion = f"Add a colon `:` at the end of line {line_no}: `{stripped}:`"
        elif "expected ':'" in (exc.msg or "").lower():
            explanation = "A colon `:` is missing at the end of a header statement."
            suggestion = f"Add `:` at the end of line {line_no}."
        elif re.search(r"\bif\s+[^=]*[^=!<>]=[^=]", stripped) or re.search(
            r"\bwhile\s+[^=]*[^=!<>]=[^=]", stripped
        ):
            explanation = (
                "You used a single `=` (assignment) inside a condition instead of `==` (comparison)."
            )
            suggestion = "Replace `=` with `==` when checking equality inside `if` or `while`."
        elif "was never closed" in (exc.msg or "").lower() or self._has_unbalanced_delimiters(
            line_text
        ):
            explanation = (
                "An opening bracket `(`, `[`, `{` or quote is missing its matching closing character."
            )
            suggestion = "Count your opening and closing brackets/quotes on this line and the line above."
        elif stripped.startswith("print ") and not stripped.startswith("print("):
            explanation = (
                "In Python 3, `print` is a function, so the value to display must be wrapped in parentheses."
            )
            suggestion = f"Rewrite as `print({stripped[6:].strip()})`."
        elif prev_stripped and self._has_unbalanced_delimiters(prev_stripped):
            explanation = (
                f"The syntax error is reported on line {line_no}, but the actual cause is an "
                f"unclosed bracket or quote on line {line_no - 1}."
            )
            suggestion = f"Inspect line {line_no - 1} (`{prev_stripped}`) and close any open parentheses or brackets."

        return CodeIssue(
            category="SyntaxError",
            line=line_no,
            message=exc.msg or "Invalid syntax",
            explanation=explanation,
            suggestion=suggestion,
            code_line=line_text,
        )

    @staticmethod
    def _has_unbalanced_delimiters(text: str) -> bool:
        pairs = {"(": ")", "[": "]", "{": "}"}
        stack: List[str] = []
        in_quote: Optional[str] = None
        escaped = False
        for ch in text:
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
                continue
            if in_quote:
                if ch == in_quote:
                    in_quote = None
                continue
            if ch in ("'", '"'):
                in_quote = ch
            elif ch in pairs:
                stack.append(pairs[ch])
            elif ch in pairs.values():
                if not stack or stack[-1] != ch:
                    return True
                stack.pop()
        return bool(stack or in_quote)

    def _extract_constructs(self, tree: ast.AST, result: AnalysisResult) -> None:
        seen_vars: List[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                args = [a.arg for a in node.args.args]
                result.functions.append(f"{node.name}({', '.join(args)})")
            elif isinstance(node, ast.For):
                target = ast.unparse(node.target)
                iter_expr = ast.unparse(node.iter)
                result.loops.append(f"for {target} in {iter_expr}")
            elif isinstance(node, ast.While):
                cond = ast.unparse(node.test)
                result.loops.append(f"while {cond}")
            elif isinstance(node, ast.If):
                result.conditionals += 1
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id not in seen_vars:
                        seen_vars.append(target.id)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    result.imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                result.imports.append(node.module)
        result.variables = seen_vars

    def _check_common_pitfalls(
        self, tree: ast.AST, source_lines: List[str]
    ) -> List[CodeIssue]:
        hints: List[CodeIssue] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
                if isinstance(node.right, ast.Constant) and node.right.value == 0:
                    hints.append(
                        CodeIssue(
                            category="LogicHint",
                            line=node.lineno,
                            message="Division by literal zero detected",
                            explanation="Dividing or taking modulo by 0 will always raise ZeroDivisionError at runtime.",
                            suggestion="Ensure the divisor is non-zero or guard it with `if divisor != 0:`.",
                            code_line=self._get_line(source_lines, node.lineno),
                        )
                    )
            elif isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], ast.Eq):
                if (
                    node.comparators
                    and isinstance(node.comparators[0], ast.Constant)
                    and node.comparators[0].value is None
                ):
                    hints.append(
                        CodeIssue(
                            category="LogicHint",
                            line=node.lineno,
                            message="Use `is None` instead of `== None`",
                            explanation="In Python, identity comparison with `None` is safer and follows PEP 8.",
                            suggestion="Replace `== None` with `is None`.",
                            code_line=self._get_line(source_lines, node.lineno),
                        )
                    )
        return hints

    def _build_line_walkthrough(
        self, tree: ast.Module, source_lines: List[str]
    ) -> List[str]:
        steps: List[str] = []
        for stmt in tree.body:
            steps.extend(self._describe_statement(stmt, indent=0))
        return steps

    def _describe_statement(self, stmt: ast.stmt, indent: int) -> List[str]:
        pad = "  " * indent
        line_prefix = f"{pad}Line {stmt.lineno}: "
        lines: List[str] = []

        if isinstance(stmt, ast.FunctionDef):
            args = ", ".join(a.arg for a in stmt.args.args) or "no parameters"
            lines.append(f"{line_prefix}Defines function `{stmt.name}` taking ({args}).")
            for child in stmt.body:
                lines.extend(self._describe_statement(child, indent + 1))
        elif isinstance(stmt, ast.Assign):
            targets = ", ".join(ast.unparse(t) for t in stmt.targets)
            value = ast.unparse(stmt.value)
            lines.append(f"{line_prefix}Stores `{value}` into variable `{targets}`.")
        elif isinstance(stmt, ast.AugAssign):
            target = ast.unparse(stmt.target)
            value = ast.unparse(stmt.value)
            op_map: Dict[type, str] = {
                ast.Add: "increases",
                ast.Sub: "decreases",
                ast.Mult: "multiplies",
                ast.Div: "divides",
            }
            verb = op_map.get(type(stmt.op), "updates")
            lines.append(f"{line_prefix}{verb.capitalize()} `{target}` using `{value}`.")
        elif isinstance(stmt, ast.If):
            cond = ast.unparse(stmt.test)
            lines.append(f"{line_prefix}Checks condition `{cond}`.")
            for child in stmt.body:
                lines.extend(self._describe_statement(child, indent + 1))
            if stmt.orelse:
                lines.append(f"{pad}  Otherwise (else branch):")
                for child in stmt.orelse:
                    lines.extend(self._describe_statement(child, indent + 1))
        elif isinstance(stmt, ast.For):
            target = ast.unparse(stmt.target)
            iter_expr = ast.unparse(stmt.iter)
            lines.append(
                f"{line_prefix}Loops with `{target}` over each item in `{iter_expr}`."
            )
            for child in stmt.body:
                lines.extend(self._describe_statement(child, indent + 1))
        elif isinstance(stmt, ast.While):
            cond = ast.unparse(stmt.test)
            lines.append(f"{line_prefix}Repeats block while `{cond}` stays True.")
            for child in stmt.body:
                lines.extend(self._describe_statement(child, indent + 1))
        elif isinstance(stmt, ast.Return):
            val = ast.unparse(stmt.value) if stmt.value else "None"
            lines.append(f"{line_prefix}Returns `{val}` back to the caller.")
        elif isinstance(stmt, ast.Expr):
            expr = ast.unparse(stmt.value)
            if isinstance(stmt.value, ast.Call) and isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "print":
                lines.append(f"{line_prefix}Prints output via `{expr}`.")
            else:
                lines.append(f"{line_prefix}Evaluates `{expr}`.")
        else:
            lines.append(f"{line_prefix}Executes `{ast.unparse(stmt)}`.")

        return lines

    def _run_safely(
        self, code: str, source_lines: List[str], result: AnalysisResult
    ) -> None:
        safe_builtins = {
            "abs": abs,
            "all": all,
            "any": any,
            "bool": bool,
            "dict": dict,
            "enumerate": enumerate,
            "float": float,
            "int": int,
            "len": len,
            "list": list,
            "max": max,
            "min": min,
            "print": print,
            "range": range,
            "reversed": reversed,
            "round": round,
            "set": set,
            "sorted": sorted,
            "str": str,
            "sum": sum,
            "tuple": tuple,
            "zip": zip,
        }
        stdout_buffer = io.StringIO()
        namespace: Dict[str, object] = {"__builtins__": safe_builtins}
        try:
            with contextlib.redirect_stdout(stdout_buffer):
                exec(compile(code, "<learner_code>", "exec"), namespace, namespace)
            result.execution_output = stdout_buffer.getvalue().strip()
        except Exception as exc:
            tb = traceback.extract_tb(exc.__traceback__)
            err_line = tb[-1].lineno if tb else None
            err_type = type(exc).__name__
            explanation, suggestion = self._explain_runtime_error(err_type, str(exc))
            result.issues.append(
                CodeIssue(
                    category=err_type,
                    line=err_line,
                    message=str(exc),
                    explanation=explanation,
                    suggestion=suggestion,
                    code_line=self._get_line(source_lines, err_line),
                )
            )
            result.execution_output = stdout_buffer.getvalue().strip()

    @staticmethod
    def _explain_runtime_error(err_type: str, msg: str) -> tuple[str, str]:
        guides = {
            "ZeroDivisionError": (
                "Python tried to divide a number by 0, which is mathematically undefined.",
                "Add an `if divisor == 0:` check before dividing.",
            ),
            "NameError": (
                "A variable or function name was used before it was defined (or has a typo).",
                "Check spelling and make sure the variable is assigned above this line.",
            ),
            "TypeError": (
                "An operation was applied to incompatible data types (for example, adding a string and an integer).",
                "Convert types explicitly using `int()`, `float()`, or `str()`, or check function arguments.",
            ),
            "IndexError": (
                "Your code tried to access a list/string position that does not exist (remember Python indexing starts at 0).",
                "Verify that your index is between `0` and `len(sequence) - 1`.",
            ),
            "KeyError": (
                "Your code tried to look up a dictionary key that is not present.",
                "Use `my_dict.get(key, default_value)` or check `if key in my_dict:` first.",
            ),
            "ValueError": (
                "The function received the right type of input, but an invalid value (e.g., `int('abc')`).",
                "Validate user input before converting or passing it to the function.",
            ),
        }
        return guides.get(
            err_type,
            (
                f"Python stopped while running the program because of `{err_type}: {msg}`.",
                "Inspect the variables and values on the failing line step by step.",
            ),
        )
