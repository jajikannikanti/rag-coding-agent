# RAG-Augmented Coding Agent with Sandboxed Execution

An AI coding agent that retrieves real documentation before writing code,
runs what it writes inside a Docker sandbox, and automatically fixes its
own mistakes using error reflection — with every step traced in LangSmith.

Built as Project 4 of a structured AI agents curriculum.

---

## What it does

1. You ask a coding question
2. The agent retrieves the 5 most relevant documentation chunks from a
   local vector store (ChromaDB)
3. It generates code grounded in those actual docs — not from memory
4. It runs that code inside a Docker container with no network access,
   capped memory, and a hard timeout
5. If the code fails, it reads the error and rewrites — up to 3 times
6. Every retrieval, prompt, and execution is traced in LangSmith

---

## Architecture

retrieve → generate → execute → [exit 0] → success
↓
[exit ≠ 0]
↓
reflect → generate (retry, max 3)

Four LangGraph nodes:
- `retrieve` — embeds the question, pulls top-5 chunks from ChromaDB
- `generate` — builds prompt from chunks + error (if any), calls LLM
- `execute`  — runs code in Docker sandbox, captures exit code + output
- `reflect`  — packages the error into state, increments retry counter

---

Get a free LangSmith key at smith.langchain.com

---

## Usage

**Step 1 — add docs to index**

Drop `.md` files into `docs/`. The agent retrieves from whatever
is in there. See `docs/widgets.md`, `docs/sprockets.md`,
`docs/gears.md` for the included test corpus.

**Step 2 — build the vector store**

```bash
python scripts/ingest.py
```

Outputs: `chroma_db/` with embedded chunks. Rerun only when docs change.
Always `rm -rf chroma_db` first or the old chunks persist alongside new ones.

**Step 3 — verify pieces work before running the agent**

```bash
# Does retrieval return relevant chunks?
python tests/test_rag.py

# Does the sandbox capture exit codes and errors correctly?
python tests/test_sandbox.py
```

Both should print `ok`. Fix either before touching the full graph.

**Step 4 — run**

```bash
python main.py
```

Edit the `question` in `main.py` before running:
```python
result = app.invoke({
    "question": "forge a titanium sprocket with 20 teeth, \
                 make a red widget of size 5, assemble them, \
                 print whether assembly succeeded",
    "retries": 0
})
```

**Step 5 — read the trace**

Open smith.langchain.com → your project → latest run.
Click through each node and check:
- Did `retrieve` pull the right file?
- Did the error from attempt 1 appear in attempt 2's prompt?
- What did Docker actually return?

---

## Key technical details

**Chunking** uses `RecursiveCharacterTextSplitter.from_tiktoken_encoder()`
not the default constructor — so chunk_size=512 means 512 *tokens*,
not 512 characters.

**Embeddings** use `sentence-transformers/all-MiniLM-L6-v2` locally —
no API key, no rate limits during development.

**Chroma has two different constructors:**
- `Chroma.from_documents(...)` — builds a new store (ingest.py)
- `Chroma(persist_directory=...)` — opens an existing store (rag.py)
Using the wrong one is the most common first bug.

**Sandbox timeout:** `container.wait(timeout=N)` raises on the *client*
side — it does not stop the container. The `container.kill()` in the
except block is mandatory, not optional.

**Retry cap:** state["retries"] is capped at 3. Without it, code that
imports a missing library will loop forever since regeneration can't
fix a missing package.

**LangSmith env vars:** current names are `LANGSMITH_TRACING` and
`LANGSMITH_API_KEY`. The older `LANGCHAIN_TRACING_V2` /
`LANGCHAIN_API_KEY` may still work for back-compat but use the new ones.

---

## Swapping the LLM

Everything talks to `src/llm.py`. Change one file, nothing else moves:

```python
# Anthropic
import anthropic
client = anthropic.Anthropic()
def llm_generate(prompt): ...

# OpenAI
from openai import OpenAI
client = OpenAI()
def llm_generate(prompt): ...

# Groq
from groq import Groq
client = Groq()
def llm_generate(prompt): ...
```

---

## Academic foundation

Error reflection is based on **Reflexion: Language Agents with Verbal
Reinforcement Learning** (Shinn et al., NeurIPS 2023).
arxiv.org/abs/2303.11366

Core idea: instead of updating model weights from failure (expensive),
feed the failure back as language into the next prompt (free). The
agent's own traceback becomes its training signal for the next attempt.

---

## What each file teaches

| File | Concept |
|------|---------|
| `scripts/ingest.py` | RAG pipeline: chunk → embed → store |
| `src/rag.py` | Vector similarity search at query time |
| `src/sandbox.py` | Sandboxed code execution, resource limits |
| `src/agent.py` | LangGraph: state, nodes, conditional edges |
| `src/llm.py` | Provider abstraction |
| `main.py` | Graph compilation vs invocation |
| LangSmith trace | Debugging multi-node agentic loops |

## sample output

{'question': 'write a function that...', 'chunks': ['# Sprocket API\n\n## forge_sprocket(teeth: int, material: str = "steel") -> Sprocket\n\nForges a sprocket with the given tooth count.\n\n- `teeth` must be between 8 and 64 inclusive. Raises `ValueError("teeth out of range")` outside that range.\n- `material` options: `"steel"`, `"titanium"`, `"brass"`. Titanium sprockets cost 3x but have `.durability = 10`; steel has `.durability = 5`; brass has `.durability = 2`.\n\n## inspect_sprocket(sprocket: Sprocket) -> dict', '# Widget API\n\n## make_widget(size: int, color: str = "red") -> Widget\n\nCreates a widget of the given size.\n\n- `size` must be a positive integer. Raises `ValueError("size must be positive")` if size <= 0.\n- `color` must be one of: `"red"`, `"blue"`, `"green"`. Raises `ValueError("invalid color")` for anything else.\n- Returns a `Widget` object with attributes `.size` and `.color`.\n\n## paint_widget(widget: Widget, new_color: str) -> Widget\n\nRepaints an existing widget. Mutates and returns the same widget.', '## inspect_sprocket(sprocket: Sprocket) -> dict\n\nReturns `{"teeth": int, "material": str, "durability": int}`. Read-only, never raises.', '# Gear API\n\n## assemble_gear(sprocket: Sprocket, widget: Widget) -> Gear\n\nCombines a sprocket and widget into a gear.\n\n- Raises `ValueError("incompatible color")` if `widget.color == "blue"` — blue widgets are structurally incompatible with any sprocket. This is the one cross-module gotcha in this whole fake library; deliberately weird so you can tell if the model actually read this file or just guessed.\n\n## gear_ratio(gear_a: Gear, gear_b: Gear) -> float', 'Returns `gear_a.sprocket.teeth / gear_b.sprocket.teeth`. Raises `ZeroDivisionError` if `gear_b.sprocket.teeth == 0` (which forge_sprocket should never actually allow — if you ever see this raised, something upstream skipped validation).'], 'code': '```python\n# Mock classes for demonstration purposes, as the actual API classes are not provided\nclass Sprocket:\n    def __init__(self, teeth: int, material: str, durability: int):\n        self.teeth = teeth\n        self.material = material\n        self.durability = durability\n\nclass Widget:\n    def __init__(self, size: int, color: str):\n        self.size = size\n        self.color = color\n\nclass Gear:\n    def __init__(self, sprocket: Sprocket, widget: Widget):\n        self.sprocket = sprocket\n        self.widget = widget\n\n# Mock API functions based on the provided documentation\ndef forge_sprocket(teeth: int, material: str = "steel") -> Sprocket:\n    """\n    Forges a sprocket with the given tooth count.\n    - `teeth` must be between 8 and 64 inclusive. Raises `ValueError("teeth out of range")` outside that range.\n    - `material` options: `"steel"`, `"titanium"`, `"brass"`.\n    """\n    if not (8 <= teeth <= 64):\n        raise ValueError("teeth out of range")\n    \n    material_durability = {\n        "steel": 5,\n        "titanium": 10,\n        "brass": 2\n    }\n    \n    if material not in material_durability:\n        # Docs implied, but not explicitly stated for material validation.\n        # Adding for robustness, similar to "invalid color" for widget.\n        raise ValueError(f"invalid material: {material}")\n\n    durability = material_durability[material]\n    return Sprocket(teeth=teeth, material=material, durability=durability)\n\ndef inspect_sprocket(sprocket: Sprocket) -> dict:\n    """\n    Returns `{"teeth": int, "material": str, "durability": int}`. Read-only, never raises.\n    """\n    return {"teeth": sprocket.teeth, "material": sprocket.material, "durability": sprocket.durability}\n\ndef make_widget(size: int, color: str = "red") -> Widget:\n    """\n    Creates a widget of the given size.\n    - `size` must be a positive integer. Raises `ValueError("size must be positive")` if size <= 0.\n    - `color` must be one of: `"red"`, `"blue"`, `"green"`. Raises `ValueError("invalid color")` for anything else.\n    """\n    if size <= 0:\n        raise ValueError("size must be positive")\n    \n    valid_colors = {"red", "blue", "green"}\n    if color not in valid_colors:\n        raise ValueError("invalid color")\n        \n    return Widget(size=size, color=color)\n\ndef paint_widget(widget: Widget, new_color: str) -> Widget:\n    """\n    Repaints an existing widget. Mutates and returns the same widget.\n    """\n    valid_colors = {"red", "blue", "green"}\n    if new_color not in valid_colors:\n        raise ValueError("invalid color")\n    widget.color = new_color\n    return widget\n\ndef assemble_gear(sprocket: Sprocket, widget: Widget) -> Gear:\n    """\n    Combines a sprocket and widget into a gear.\n    - Raises `ValueError("incompatible color")` if `widget.color == "blue"`.\n    """\n    if widget.color == "blue":\n        raise ValueError("incompatible color")\n    return Gear(sprocket=sprocket, widget=widget)\n\ndef gear_ratio(gear_a: Gear, gear_b: Gear) -> float:\n    """\n    Returns `gear_a.sprocket.teeth / gear_b.sprocket.teeth`.\n    Raises `ZeroDivisionError` if `gear_b.sprocket.teeth == 0`.\n    """\n    if gear_b.sprocket.teeth == 0:\n        raise ZeroDivisionError("gear_b sprocket has 0 teeth, cannot calculate ratio")\n    return gear_a.sprocket.teeth / gear_b.sprocket.teeth\n\n# The requested function to create a gear safely, handling all specified validations.\n# This function demonstrates the interaction with the mocked API.\ndef create_gear_safely(teeth: int, material: str, size: int, color: str) -> Gear:\n    """\n    Creates a gear by forging a sprocket and making a widget,\n    ensuring all validation rules and incompatibilities are respected.\n    \n    Args:\n        teeth (int): The number of teeth for the sprocket.\n        material (str): The material for the sprocket ("steel", "titanium", "brass").\n        size (int): The size of the widget.\n        color (str): The color of the widget ("red", "blue", "green").\n        \n    Returns:\n        Gear: A newly assembled Gear object.\n        \n    Raises:\n        ValueError: For any invalid input to forge_sprocket or make_widget,\n                    or if the widget color is "blue" (incompatible).\n    """\n    # 1. Forge the sprocket (includes teeth and material validation)\n    sprocket = forge_sprocket(teeth=teeth, material=material)\n    \n    # 2. Make the widget (includes size and color validation)\n    widget = make_widget(size=size, color=color)\n    \n    # 3. Assemble the gear (includes the blue widget incompatibility check)\n    gear = assemble_gear(sprocket=sprocket, widget=widget)\n    \n    return gear\n\n# Example Usage (optional, for testing):\nif __name__ == "__main__":\n    print("--- Testing create_gear_safely ---")\n\n    # Valid case\n    try:\n        gear1 = create_gear_safely(teeth=32, material="steel", size=10, color="red")\n        print(f"Successfully created Gear 1: Sprocket({gear1.sprocket.teeth}, {gear1.sprocket.material}), Widget({gear1.widget.size}, {gear1.widget.color})")\n    except ValueError as e:\n        print(f"Failed to create Gear 1: {e}")\n\n    # Another valid case\n    try:\n        gear2 = create_gear_safely(teeth=60, material="titanium", size=5, color="green")\n        print(f"Successfully created Gear 2: Sprocket({gear2.sprocket.teeth}, {gear2.sprocket.material}), Widget({gear2.widget.size}, {gear2.widget.color})")\n    except ValueError as e:\n        print(f"Failed to create Gear 2: {e}")\n\n    # Case: Invalid teeth count\n    try:\n        create_gear_safely(teeth=7, material="steel", size=10, color="red")\n    except ValueError as e:\n        print(f"Expected error caught (teeth out of range): {e}")\n\n    # Case: Invalid material\n    try:\n        create_gear_safely(teeth=32, material="aluminum", size=10, color="red")\n    except ValueError as e:\n        print(f"Expected error caught (invalid material): {e}")\n\n    # Case: Invalid widget size\n    try:\n        create_gear_safely(teeth=32, material="steel", size=0, color="red")\n    except ValueError as e:\n        print(f"Expected error caught (size must be positive): {e}")\n\n    # Case: Invalid widget color\n    try:\n        create_gear_safely(teeth=32, material="steel", size=10, color="purple")\n    except ValueError as e:\n        print(f"Expected error caught (invalid color for widget): {e}")\n\n    # Case: Blue widget incompatibility\n    try:\n        create_gear_safely(teeth=32, material="steel", size=10, color="blue")\n    except ValueError as e:\n        print(f"Expected error caught (incompatible color for gear assembly): {e}")\n\n    print("\\n--- Testing gear_ratio with created gears ---")\n    try:\n        if \'gear1\' in locals() and \'gear2\' in locals():\n            ratio = gear_ratio(gear1, gear2)\n            print(f"Gear ratio of Gear 1 (teeth {gear1.sprocket.teeth}) to Gear 2 (teeth {gear2.sprocket.teeth}): {ratio}")\n        else:\n            print("Not enough valid gears created to test ratio.")\n    except Exception as e:\n        print(f"Error calculating gear ratio: {e}")\n```', 'exit_code': 1, 'output': '  File "/workspace/snippet.py", line 1\n    ```python\n    ^\nSyntaxError: invalid syntax\n', 'error': '  File "/workspace/snippet.py", line 1\n    ```python\n    ^\nSyntaxError: invalid syntax\n', 'retries': 3}