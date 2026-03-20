# TechGadgets Customer Support Agent

A customer support agent for TechGadgets Inc. Used as a test target for [Ash](https://github.com/shreyaskaps/ashr) on-call agent optimization.

## Known Issues (for Ash to find and fix)

- Overlapping tool descriptions (search_orders vs lookup_order)
- Permissive tool use instructions ("you can use" instead of "you MUST use")
- No grounding constraints (hallucination risk)
- Missing date format in tool schemas
- No prompt injection defense

## Running

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=sk-...
python agent.py
```
