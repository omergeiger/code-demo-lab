import os
import ast
import operator
from dotenv import load_dotenv
import anthropic

load_dotenv()

MODEL = "claude-haiku-4-5-20251001"
INPUT_COST_PER_TOKEN = 1.00 / 1_000_000
OUTPUT_COST_PER_TOKEN = 5.00 / 1_000_000

TOOLS = [
    {
        "name": "calculator",
        "description": "Evaluate a basic arithmetic expression and return the result.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "A math expression to evaluate, e.g. '2 + 3 * 4'",
                }
            },
            "required": ["expression"],
        },
    }
]

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval_node(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp):
        op = _OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported operator: {node.op}")
        return op(_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp):
        op = _OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported operator: {node.op}")
        return op(_eval_node(node.operand))
    raise ValueError(f"Unsupported expression node: {node}")


def run_calculator(expression: str) -> str:
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_node(tree.body)
        return str(result)
    except Exception as e:
        return f"Error: {e}"


def execute_tool(name: str, tool_input: dict) -> str:
    if name == "calculator":
        return run_calculator(tool_input["expression"])
    return f"Unknown tool: {name}"


def chat():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is not set. Add it to .env (copy .env.example at the repo root) or export it.")
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    messages = []
    total_input = 0
    total_output = 0

    print("Anthropic SDK basics demo — streaming multi-turn chat with tool use")
    print("Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() == "exit":
            break

        messages.append({"role": "user", "content": user_input})

        # Agentic loop: keep going while Claude wants to use tools
        while True:
            with client.messages.stream(
                model=MODEL,
                max_tokens=1024,
                tools=TOOLS,
                messages=messages,
            ) as stream:
                print("Claude: ", end="", flush=True)
                for text in stream.text_stream:
                    print(text, end="", flush=True)
                response = stream.get_final_message()

            total_input += response.usage.input_tokens
            total_output += response.usage.output_tokens

            if response.stop_reason != "tool_use":
                print()  # newline after streamed text
                messages.append({"role": "assistant", "content": response.content})
                break

            # Handle tool calls
            print()  # newline before tool output
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    print(f"[tool: {block.name}({block.input}) -> {result}]")
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        }
                    )

            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

    input_cost = total_input * INPUT_COST_PER_TOKEN
    output_cost = total_output * OUTPUT_COST_PER_TOKEN
    print(f"\n--- Session stats ---")
    print(f"Input tokens:  {total_input:,}  (${input_cost:.6f})")
    print(f"Output tokens: {total_output:,}  (${output_cost:.6f})")
    print(f"Total cost:    ${input_cost + output_cost:.6f}")


if __name__ == "__main__":
    chat()
