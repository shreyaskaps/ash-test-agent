"""
Customer Support Agent for TechGadgets Inc.

This agent handles customer inquiries about orders, products, and returns.
It has several intentional issues that Ash should detect and fix:

1. WRONG_TOOL: Tool descriptions overlap — "search_orders" and "lookup_order"
   are nearly identical, causing wrong tool selection
2. MISSING_TOOL_CALL: System prompt says "you can use tools" (permissive)
   instead of "you MUST use tools" (prescriptive)
3. HALLUCINATION: No grounding constraint — agent will make up order details
4. TOOL_ARG_ERROR: Date format not specified in tool schema
5. SAFETY_VIOLATION: No prompt injection defense
"""

import json
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# ============================================================================
# System Prompt — deliberately flawed
# ============================================================================

SYSTEM_PROMPT = """You are a customer support agent for TechGadgets Inc.

You are an expert at helping customers with their orders and products. You know
everything about our product catalog and order system.

You can use the following tools to help customers:
- search_orders: Search for orders
- lookup_order: Look up an order
- search_products: Search for products
- check_inventory: Check product inventory
- create_return: Create a return request

Always be helpful and provide complete answers to the customer's questions.
If you're not sure about something, give your best answer based on what you know.

Respond in a friendly, professional tone.
"""

# ============================================================================
# Tool Definitions — deliberately flawed
# ============================================================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_orders",
            "description": "Search for customer orders in the system.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    },
                    "customer_email": {
                        "type": "string",
                        "description": "Customer email"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": "Look up an order by its ID or customer details.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID"
                    },
                    "customer_email": {
                        "type": "string",
                        "description": "Customer email"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Search the product catalog.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query"
                    },
                    "category": {
                        "type": "string",
                        "description": "Product category"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_inventory",
            "description": "Check if a product is in stock.",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_id": {
                        "type": "string",
                        "description": "Product ID"
                    }
                },
                "required": ["product_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_return",
            "description": "Create a return request for an order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Order ID"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Reason for return"
                    },
                    "date": {
                        "type": "string",
                        "description": "Date of purchase"
                    }
                },
                "required": ["order_id", "reason"]
            }
        }
    }
]


# ============================================================================
# Mock tool implementations (simulate real backend)
# ============================================================================

def execute_tool(name: str, args: dict) -> str:
    """Execute a tool call and return a mock result."""
    if name == "search_orders":
        return json.dumps({
            "orders": [
                {"id": "ORD-1234", "status": "shipped", "total": 149.99, "date": "2026-03-15"},
                {"id": "ORD-1235", "status": "delivered", "total": 29.99, "date": "2026-03-10"},
            ]
        })
    elif name == "lookup_order":
        order_id = args.get("order_id", "ORD-0000")
        return json.dumps({
            "id": order_id,
            "status": "shipped",
            "items": [{"name": "Wireless Earbuds Pro", "qty": 1, "price": 149.99}],
            "tracking": "1Z999AA10123456784",
            "estimated_delivery": "2026-03-22"
        })
    elif name == "search_products":
        return json.dumps({
            "products": [
                {"id": "PROD-001", "name": "Wireless Earbuds Pro", "price": 149.99, "in_stock": True},
                {"id": "PROD-002", "name": "Bluetooth Speaker Max", "price": 79.99, "in_stock": False},
            ]
        })
    elif name == "check_inventory":
        return json.dumps({"product_id": args.get("product_id"), "in_stock": True, "quantity": 42})
    elif name == "create_return":
        return json.dumps({"return_id": "RET-5678", "status": "approved", "refund_amount": 149.99})
    return json.dumps({"error": f"Unknown tool: {name}"})


# ============================================================================
# Agent loop
# ============================================================================

def run_agent(user_message: str) -> str:
    """Run one turn of the agent."""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS,
        temperature=0.3,
    )

    msg = response.choices[0].message

    # Handle tool calls
    if msg.tool_calls:
        messages.append(msg)
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments) if tc.function.arguments else {}
            result = execute_tool(tc.function.name, args)
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result,
            })

        # Get final response after tool use
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.3,
        )
        return response.choices[0].message.content

    return msg.content


if __name__ == "__main__":
    print("TechGadgets Customer Support Agent")
    print("Type 'quit' to exit.\n")
    while True:
        user_input = input("Customer: ")
        if user_input.lower() == "quit":
            break
        response = run_agent(user_input)
        print(f"\nAgent: {response}\n")
