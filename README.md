# AI-Driven Interactive Code Assistant & Debugger

A Python-based learning-assistant prototype built to help beginner programmers understand programming logic, diagnose common syntax and runtime errors, and learn through structured, step-by-step explanations.

## Features

- **Syntax & Logic Error Debugger**: Uses Python's `ast` parser and safe diagnostic checks to pinpoint common beginner mistakes (missing colons, unmatched parentheses/brackets, indentation errors, `=` vs `==`, `NameError`, `ZeroDivisionError`, `IndexError`, etc.) and suggest clear fixes.
- **Structured Prompt Engineering**: Formats coding questions, broken code, and logic-trace requests into beginner-focused, step-by-step prompts ready for LLMs (OpenAI Chat Completions API) or offline rule-based tutoring.
- **Step-by-Step Logic Explainer**: Inspects functions, loops, conditionals, and recursion in code and walks learners through how execution flows.
- **Offline + OpenAI API Support**: Works 100% offline with a built-in rule-based tutor, and automatically upgrades to OpenAI responses when `OPENAI_API_KEY` is configured.
- **Multiple Interfaces**: Interactive CLI (`main.py`), Streamlit web app (`app.py`), and a Google Colab notebook (`colab_notebook.ipynb`).

## Project Structure

```text
ai-code-assistant-debugger/
├── src/
│   ├── __init__.py
│   ├── prompts.py       # Structured prompt templates for beginner learners
│   ├── analyzer.py      # AST syntax checker, construct extractor & runtime diagnostics
│   └── assistant.py     # CodeLearningAssistant (offline tutor + OpenAI API client)
├── examples/
│   ├── broken_syntax.py
│   ├── broken_runtime.py
│   └── binary_search.py
├── tests/
│   └── test_assistant.py
├── main.py              # Interactive CLI entry point
├── app.py               # Streamlit interactive UI
├── colab_notebook.ipynb # Google Colab interactive learning notebook
├── requirements.txt
└── README.md
```

## Quick Start

```bash
# Run interactive CLI
python main.py

# Run quick demo on sample files
python main.py --demo

# Debug a specific Python file
python main.py --debug examples/broken_syntax.py

# Launch Streamlit UI
streamlit run app.py

# Run tests
pytest -v
```

### Optional OpenAI API Mode

Set `OPENAI_API_KEY` in your environment to route structured prompts to the OpenAI Chat Completions API:

```powershell
$env:OPENAI_API_KEY="your-api-key"
python main.py
```
