"""Quiz generation logic, independent of Streamlit presentation."""

from __future__ import annotations

import os

from .models import MCQ, QuizPayload


# Fixed, subject-specific questions for offline mode. Each row is:
# question, A, B, C, D, correct option, explanation.
QUESTION_BANK = {
    "Python basics": [
        ("Which keyword begins a function definition in Python?", "func", "def", "function", "lambda", "B", "The def keyword begins a named function definition."),
        ("What does len([2, 4, 6]) return?", "2", "3", "4", "6", "B", "The list contains three elements."),
        ("Which built-in collection is mutable?", "tuple", "str", "list", "frozenset", "C", "A list can be changed after it is created."),
        ("What values does list(range(3)) contain?", "[1, 2, 3]", "[0, 1, 2]", "[0, 1, 2, 3]", "[3]", "B", "range(3) starts at zero and stops before three."),
        ("Which expression tests whether x is equal to 5?", "x = 5", "x == 5", "x := 5", "x != 5", "B", "The == operator compares values for equality."),
        ("What does the expression {x: x * x for x in range(3)} create?", "A list of squares", "A dictionary mapping each number to its square", "A set of strings", "A generator of keys only", "B", "A dictionary comprehension creates key:value pairs for each iteration."),
        ("Which statement handles an exception raised inside a try block?", "catch", "except", "ensure", "raise", "B", "An except clause handles matching exceptions from the try block."),
        ("What is the result of 'py' + 'thon'?", "py thon", "python", "['py', 'thon']", "TypeError", "B", "The + operator concatenates two strings."),
        ("When a function reaches the end without a return statement, what does it return?", "0", "False", "None", "An empty string", "C", "Python functions return None implicitly when no return value is specified."),
        ("Which list method adds one item to the end of a list?", "append()", "extend_one()", "insert_end()", "push()", "A", "append(value) adds a single value to the end of a list."),
    ],
    "SQL fundamentals": [
        ("Which SQL statement retrieves rows from a table?", "GET", "SELECT", "FETCH TABLE", "READ", "B", "SELECT retrieves data from one or more tables."),
        ("Which clause filters rows before grouping?", "ORDER BY", "WHERE", "HAVING", "LIMIT", "B", "WHERE filters input rows before grouping and aggregation."),
        ("Which constraint uniquely identifies each row in a table?", "Foreign key", "Primary key", "CHECK", "DEFAULT", "B", "A primary key uniquely identifies each row."),
        ("Which aggregate function counts rows?", "SUM()", "COUNT()", "AVG()", "MAX()", "B", "COUNT() returns the number of rows or non-null values."),
        ("Which join keeps every row from the left table, even without a match?", "INNER JOIN", "RIGHT JOIN", "LEFT JOIN", "CROSS JOIN", "C", "LEFT JOIN preserves all rows from its left input."),
        ("Which clause filters grouped results after aggregation?", "WHERE", "HAVING", "FROM", "DISTINCT", "B", "HAVING filters groups after GROUP BY and aggregate calculations."),
        ("What does INSERT INTO do?", "Adds rows to a table", "Changes a table name", "Deletes a database", "Sorts query results", "A", "INSERT INTO adds one or more records to a table."),
        ("Which command changes existing rows in a table?", "ALTER", "UPDATE", "REPLACE TABLE", "MODIFY DATABASE", "B", "UPDATE changes column values in rows matching its condition."),
        ("What does a foreign key represent?", "A column that references a key in another table", "A key stored outside the database", "A column that must contain unique values", "An encrypted primary key", "A", "A foreign key establishes a relationship by referencing another table's key."),
        ("Which ACID property means a transaction happens completely or not at all?", "Consistency", "Isolation", "Atomicity", "Durability", "C", "Atomicity prevents a transaction from being partially applied."),
    ],
    "Data Structures": [
        ("Which structure follows last-in, first-out order?", "Queue", "Stack", "Tree", "Graph", "B", "A stack removes the most recently added item first."),
        ("Which structure commonly processes items in first-in, first-out order?", "Stack", "Queue", "Heap", "Set", "B", "A queue serves items in the order they were added."),
        ("What is the average lookup time in a well-sized hash table?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "A", "Hash tables provide constant-time average lookup under typical assumptions."),
        ("Which tree traversal visits the root before its subtrees?", "Postorder", "Inorder", "Preorder", "Reverse-order", "C", "Preorder processes the current node before its subtrees."),
        ("Which structure is suited to repeatedly extracting the smallest item?", "Min-heap", "Stack", "Linked list", "Hash set", "A", "A min-heap keeps the smallest item at its root."),
        ("In a singly linked list, how does a node reach the next node?", "Through a next reference", "By its array index", "Through the root pointer", "By sorting the list", "A", "Each node stores a reference to the next node in the chain."),
        ("What is the worst-case search time in an unbalanced binary search tree with n nodes?", "O(1)", "O(log n)", "O(n)", "O(n log n)", "C", "An unbalanced tree can become a chain, requiring a linear scan."),
        ("Which data structure is commonly used for breadth-first graph traversal?", "Stack", "Queue", "Min-heap", "Hash map only", "B", "A queue visits discovered vertices in breadth-first order."),
        ("What does a hash collision mean?", "Two keys map to the same hash-table location", "A key is missing from the table", "The table has been sorted", "A value has two types", "A", "A collision occurs when distinct keys map to the same bucket or index."),
        ("Which sorting algorithm has O(n log n) worst-case time and uses a heap?", "Bubble sort", "Insertion sort", "Heap sort", "Selection sort", "C", "Heap sort builds a heap and repeatedly removes its maximum or minimum."),
    ],
    "Operating Systems": [
        ("What is a process?", "A program in execution", "A file extension", "A network packet", "A compiler warning", "A", "A process is an executing program with associated state and resources."),
        ("Which operating-system component chooses the next runnable process?", "Scheduler", "Linker", "Loader", "Shell", "A", "The scheduler allocates CPU time among runnable tasks."),
        ("What does virtual memory provide to a process?", "A logical address space", "A faster CPU clock", "A backup network", "A file format", "A", "Virtual memory gives processes a logical address space managed by the OS."),
        ("Which condition is one of the necessary Coffman conditions for deadlock?", "Circular wait", "Unlimited resources", "No processes", "Read-only memory", "A", "Circular wait is one of the four necessary Coffman conditions."),
        ("What is a context switch?", "Saving one task's state and restoring another's", "Deleting a process", "Formatting a disk", "Compiling source code", "A", "The OS saves execution state for one task and loads another task's state."),
        ("What is a thread within a process?", "A unit of execution that shares process resources", "A separate disk partition", "A type of file system", "A network address", "A", "Threads execute independently while sharing resources such as process memory."),
        ("What is the purpose of a mutex?", "To provide mutual exclusion for shared data", "To allocate virtual addresses", "To schedule disk blocks", "To compress process memory", "A", "A mutex allows one thread at a time to enter a protected critical section."),
        ("In round-robin scheduling, what happens when a process uses its time quantum?", "It moves to the end of the ready queue if it is still runnable", "It permanently exits", "It gains the highest priority", "Its memory is cleared", "A", "Round-robin gives each runnable process a turn and cycles unfinished work."),
        ("What is a page fault?", "An access to a page that is not currently in physical memory", "A corrupted CPU instruction", "A failed process creation", "A disk formatting error", "A", "The OS handles a page fault by locating or loading the requested page."),
        ("Which resource can be used to coordinate access to a limited number of identical resources?", "Counting semaphore", "Program counter", "Page table", "Instruction cache", "A", "A counting semaphore tracks available instances and limits concurrent access."),
    ],
    "LLM Fundamentals": [
        ("What does an autoregressive language model predict during generation?", "A likely next token", "A CPU instruction", "A database key", "A screen pixel", "A", "Autoregressive models generate by predicting the next token from prior context."),
        ("What is a token in language-model processing?", "A chunk of text processed by the model", "A user password", "A database table", "A network cable", "A", "Tokens can represent word pieces, whole words, or punctuation."),
        ("What does increasing sampling temperature generally do?", "Increases output variability", "Guarantees factual answers", "Shortens every prompt", "Disables tokenization", "A", "Higher temperature makes the next-token distribution less concentrated."),
        ("What is retrieval-augmented generation designed to do?", "Ground a generated response in retrieved information", "Train a model from scratch for each request", "Remove the need to validate sources", "Compress every answer to one token", "A", "RAG retrieves relevant material and supplies it as generation context."),
        ("Why validate an LLM's JSON response against a schema?", "Generated output may not match the required structure", "JSON cannot contain text", "Models only return numbers", "Validation changes model weights", "A", "Schema validation catches missing, malformed, or out-of-range fields."),
        ("What does an embedding represent?", "Text or another item as a vector of numbers", "A guaranteed factual answer", "A sequence of database transactions", "A model's source code", "A", "Embeddings map items to vectors whose geometry can capture similarity."),
        ("What is the self-attention mechanism used for in a transformer?", "Relating each token to other tokens in the context", "Encrypting model parameters", "Sorting documents alphabetically", "Removing all context from a prompt", "A", "Self-attention computes context-dependent relationships among sequence positions."),
        ("What is a hallucination in a language-model response?", "A plausible-sounding claim that is unsupported or false", "A tokenization method", "A compressed embedding", "A type of database index", "A", "A hallucination is generated content that is not grounded in reliable evidence."),
        ("Which evaluation split is best reserved for a final unbiased performance estimate?", "Training set", "Validation set", "Test set", "Prompt set", "C", "The test set should remain separate until final evaluation."),
        ("What does few-shot prompting provide to a model?", "A small number of examples in the prompt", "A full parameter update", "A larger context window by itself", "A guarantee against errors", "A", "Few-shot prompts include examples that guide the model's response pattern."),
    ],
}


def mock_quiz(subject: str, topic: str, count: int, difficulty: str) -> QuizPayload:
    """Return real, deterministic subject-bank questions for offline demos."""
    bank = QUESTION_BANK.get(subject)
    if bank is None:
        supported = ", ".join(QUESTION_BANK)
        raise ValueError(
            f"Mock mode has an actual question bank for {supported}. "
            "Choose a supported subject or switch to AI mode for a custom subject."
        )
    if not 5 <= count <= 10:
        raise ValueError("Question count must be between 5 and 10.")
    questions = [
        MCQ(
            question=question,
            options={"A": option_a, "B": option_b, "C": option_c, "D": option_d},
            correct_option=correct_option,
            explanation=explanation,
        )
        for question, option_a, option_b, option_c, option_d, correct_option, explanation
        in bank[:count]
    ]
    return QuizPayload(questions=questions)


def generate_quiz(subject: str, topic: str, count: int, difficulty: str, mode: str) -> QuizPayload:
    if mode == "Mock mode (offline)":
        return mock_quiz(subject, topic, count, difficulty)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is missing. Choose mock mode or configure the API key.")
    from openai import OpenAI

    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    prompt = f"Create exactly {count} original {difficulty} multiple-choice questions for undergraduate learners about {subject}: {topic}. Return JSON only in this schema: {{\"questions\":[{{\"question\":string,\"options\":{{\"A\":string,\"B\":string,\"C\":string,\"D\":string}},\"correct_option\":\"A|B|C|D\",\"explanation\":string}}]}}. Ensure one unambiguous correct answer and concise explanations."
    client = OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_BASE_URL") or None)
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.5,
    )
    raw = response.choices[0].message.content or ""
    payload = QuizPayload.model_validate_json(raw)
    if len(payload.questions) != count:
        raise ValueError(f"The model returned {len(payload.questions)} questions; {count} were requested.")
    return payload

