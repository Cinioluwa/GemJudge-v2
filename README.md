# Python Coding Challenge Judge

This project contains a Python-based judging framework designed to evaluate code submissions for a small coding challenge. It has evolved from a simple pass/fail script into a more robust system that provides weighted scoring, partial credit, and semantic validation.

## Features

- **Weighted Scoring**: Submissions are graded based on correctness, performance, semantic accuracy, and code hygiene.
- **Partial Credit**: Solutions that are partially correct or time out only on performance tests still receive credit for the tests they pass.
- **Semantic Snapshots**: The judge validates the output of the function against known "snapshot" values (for n=10, 18, 20) to catch solutions that pass tests but have flawed logic.
- **Code Sanitization**: Automatically comments out disallowed patterns like `input()` to prevent the judging process from hanging.
- **Clear Classification**: Submissions are categorized as `Pass`, `Partial`, `Fail`, `CollectionError`, or `Timeout` for a clear overview of the results.
- **Detailed Leaderboard**: The final output is a sorted leaderboard that ranks submissions based on their classification, score, and execution time.

## Folder Structure

```
AJ/
├── submissions/          # Contains all competitor submission files.
├── R14a.py               # The reference (or "gold") solution for the problem.
├── test_R14a.py          # The pytest test file used for evaluation.
├── run_judge.py          # The main judging script.
└── README.md             # This file.
```

## How to Use

1.  **Place Submissions**: Add the Python files for each submission into the `submissions/` directory.
2.  **Run the Judge**: Execute the main judging script from your terminal.

    ```bash
    python run_judge.py
    ```

3.  **Review Results**: The script will print a detailed breakdown for each submission, followed by a final, sorted leaderboard.

## The Challenge: Modified Fibonacci

The coding task is to implement a function `modified_fibonacci(n: int) -> list[float]` that generates a modified Fibonacci sequence where every 9th term is multiplied by 2.5 and then divided by 1.5. The `R14a.py` file contains the reference implementation.

## Customization

You can customize the judging logic by modifying the constants at the top of `run_judge.py`:
- `EXPECTED_PUBLIC_TESTS`: The number of tests in the `test_R14a.py` file.
- `WEIGHT_*`: Adjust the weights for correctness, performance, semantic checks, and hygiene.
- `PERFORMANCE_TEST_NAME`: The name of the specific test case that evaluates performance.
