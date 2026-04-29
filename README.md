# QuizGen_M2
Method 2: LLM-Based Quiz Generation

This module uses a Large Language Model (Gemini API) to generate multiple choice questions (MCQs) from input study material. The system constructs a structured prompt with strict constraints to ensure that all questions are derived only from the provided text.

Key steps include:

Extracting and preprocessing input text
Truncating content to fit model limits
Building a constrained prompt (no external knowledge, fixed output format)
Sending request to Gemini API
Parsing and validating JSON response

The LLM-based approach produces more natural, diverse, and context-aware questions compared to the rule-based method. It can generate conceptual and higher-quality MCQs but depends on API availability and may occasionally introduce slight variations from the source text.
