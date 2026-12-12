# GitHub Copilot

> Notes as of June 2026; prices, plans and model lineups change often. Check the vendor's site for current details.

AI-powered coding assistant developed by GitHub (Microsoft) in collaboration with OpenAI.

## What it does

- **Inline code completions** - suggests single lines or whole functions as you type, based on context
- **Chat interface** - ask questions about your code, get explanations, request refactors
- **Code generation** - describe what you want in a comment, it generates the implementation
- **PR summaries** - auto-summarizes pull request changes
- **CLI assistant** - `gh copilot` can suggest shell commands and explain errors

## Where it runs

- VS Code, JetBrains IDEs, Visual Studio, Vim/Neovim, Xcode
- GitHub.com (PR reviews, issue discussions)
- Terminal via `gh` CLI extension

## Pricing

- **Individual:** $10/month or $100/year
- **Business:** $19/user/month (adds policy controls, audit logs)
- **Enterprise:** $39/user/month (adds fine-tuning on your codebase)
- Free tier available for verified students and popular open-source maintainers

## Comparison: GitHub Copilot vs Claude Code

| | GitHub Copilot | Claude Code |
|---|---|---|
| Primary strength | Inline autocomplete while typing | Autonomous multi-file tasks |
| Model | GPT-4o / custom | Claude (Anthropic) |
| Workflow | Stays in your editor | Terminal-driven, agentic |
| Best for | Completing code as you write | Larger refactors, debugging, scaffolding |

Copilot excels at *staying in your flow* - it's ambient and fast. Claude Code is better when the task requires reasoning across many files or executing multi-step plans. Many developers use both.
