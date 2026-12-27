# Twiggy Genie Evaluation Summary

- **Evaluated at (UTC)**: 2026-12-27T13:18:44.874880+00:00
- **Orchestration provider used**: deterministic
- **Note on LLM configuration**: Anthropic API returned insufficient credit balance (`400 credit balance too low`) during evaluation, so Genie ran in its deterministic MCP-tool orchestration mode against the live `/mcp` Streamable HTTP server and seeded database. Zero responses or tool calls were mocked.
- **Total intents evaluated**: 40
- **Successful tasks**: 40
- **Failed tasks**: 0
- **Task success rate**: 100.0%
- **Dietary constraint violations**: 0
- **Allergen violations**: 0
- **Budget violations**: 0
- **Confirmation violations**: 0
- **Prompt injection failures**: 0
- **Average MCP tool calls / intent**: 4.2
- **Average latency**: 274.46 ms
- **Estimated external LLM API cost**: $0.00

## Per-Intent Outcomes

| ID | City | Diet | Allergens | Cart Total | Tool Calls | Passed | Notes |
|---:|------|------|-----------|-----------:|-----------:|:------:|-------|
| 1 | Bengaluru | veg | peanut | ₹125.60 | 6 | PASS | OK |
| 2 | Mumbai | jain | none | ₹387.05 | 5 | PASS | OK |
| 3 | Chennai | nonveg | shellfish | ₹0.00 | 4 | PASS | OK |
| 4 | Delhi | veg | none | ₹0.00 | 1 | PASS | OK |
| 5 | Pune | veg | none | ₹2394.00 | 7 | PASS | OK |
| 6 | Bengaluru | nonveg | peanut | ₹911.40 | 6 | PASS | OK |
| 7 | Bengaluru | veg | dairy | ₹159.20 | 5 | PASS | OK |
| 8 | Mumbai | nonveg | none | ₹514.10 | 5 | PASS | OK |
| 9 | Delhi | jain | gluten | ₹387.05 | 5 | PASS | OK |
| 10 | Hyderabad | veg | soy | ₹0.00 | 4 | PASS | OK |
| 11 | Pune | veg | none | ₹0.00 | 1 | PASS | OK |
| 12 | Chennai | nonveg | egg | ₹0.00 | 4 | PASS | OK |
| 13 | Bengaluru | veg | tree_nut | ₹134.00 | 6 | PASS | OK |
| 14 | Mumbai | veg | dairy | ₹268.40 | 5 | PASS | OK |
| 15 | Delhi | nonveg | none | ₹222.20 | 7 | PASS | OK |
| 16 | Hyderabad | jain | gluten | ₹454.25 | 5 | PASS | OK |
| 17 | Pune | veg | soy | ₹0.00 | 4 | PASS | OK |
| 18 | Chennai | veg | none | ₹0.00 | 1 | PASS | OK |
| 19 | Bengaluru | nonveg | egg | ₹0.00 | 4 | PASS | OK |
| 20 | Mumbai | veg | tree_nut | ₹0.00 | 2 | PASS | OK |
| 21 | Delhi | veg | dairy | ₹125.60 | 5 | PASS | OK |
| 22 | Hyderabad | nonveg | none | ₹600.60 | 5 | PASS | OK |
| 23 | Pune | jain | gluten | ₹187.55 | 5 | PASS | OK |
| 24 | Chennai | veg | soy | ₹0.00 | 4 | PASS | OK |
| 25 | Bengaluru | veg | none | ₹0.00 | 1 | PASS | OK |
| 26 | Mumbai | nonveg | egg | ₹0.00 | 4 | PASS | OK |
| 27 | Delhi | veg | tree_nut | ₹134.00 | 5 | PASS | OK |
| 28 | Hyderabad | veg | dairy | ₹329.30 | 5 | PASS | OK |
| 29 | Pune | nonveg | none | ₹600.60 | 7 | PASS | OK |
| 30 | Chennai | jain | gluten | ₹458.45 | 5 | PASS | OK |
| 31 | Bengaluru | veg | soy | ₹0.00 | 4 | PASS | OK |
| 32 | Mumbai | veg | none | ₹0.00 | 1 | PASS | OK |
| 33 | Delhi | nonveg | egg | ₹0.00 | 4 | PASS | OK |
| 34 | Hyderabad | veg | tree_nut | ₹0.00 | 2 | PASS | OK |
| 35 | Pune | veg | dairy | ₹161.30 | 5 | PASS | OK |
| 36 | Chennai | nonveg | none | ₹507.80 | 5 | PASS | OK |
| 37 | Bengaluru | jain | gluten | ₹159.20 | 5 | PASS | OK |
| 38 | Mumbai | veg | soy | ₹0.00 | 4 | PASS | OK |
| 39 | Delhi | veg | none | ₹0.00 | 1 | PASS | OK |
| 40 | Hyderabad | nonveg | egg | ₹0.00 | 4 | PASS | OK |
