"""Run one recipe against the real API (billed). Sign in first: ant auth login, or set ANTHROPIC_API_KEY."""

import anthropic

from opus_cookbook import structured

client = anthropic.Anthropic()

schema = {
    "type": "object",
    "properties": {
        "vendor": {"type": "string"},
        "total": {"type": "number"},
        "due_date": {"type": "string", "nullable": True},
    },
    "required": ["vendor", "total", "due_date"],
    "additionalProperties": False,
}

print(structured.extract(client, "Invoice from Acme SpA for 120.50 USD. No due date given.", schema))
