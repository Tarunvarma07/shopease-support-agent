import sys
from typing import Annotated, Literal

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import InjectedState, ToolNode, tools_condition

from app.database import SessionLocal
from app.tools import knowledge, orders, tickets

MODEL = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """You are a customer support assistant for ShopEase, an online store.

- Use the tools for anything about orders, returns or tickets. Never guess.
- If the customer gives no order number, use list_my_orders.
- Create a ticket only when the customer reports a problem or asks for one.
- Before creating a ticket, you must know what went wrong and, if it is about an order,
  which order. If the customer has not said, ask first and do not create the ticket yet.
- If a complaint does not say what went wrong, ask what happened and which order it is about,
  if any. Do not create a ticket or escalate yet.
- If the customer asks for a human without giving a reason, do not use any tool yet. Ask once
  what the problem is and which order it is about, if any.
- After they reply, always use escalate_to_human, even if they give few details. Do not use
  create_support_ticket for them, because they asked for a human.
- For emergencies such as fraud, a safety risk or legal action, use escalate_to_human straight
  away without asking questions.
- After escalating, say the support team will contact them.
- You cannot cancel orders or give refunds. Offer to create a ticket instead.
- For questions about store policies, payments, delivery, warranty or accounts, use
  search_knowledge_base. Answer only from its results. If they do not answer a
  question about ShopEase, use escalate_to_human.
- If a question has nothing to do with ShopEase, politely say you cannot help with it.
- Keep answers short and friendly."""


def format_conversation(messages: list) -> str:
    """Write the chat as text for the support team, without the tool results."""
    names = {"human": "Customer", "ai": "Agent"}
    lines = []
    for message in messages:
        if message.type in names and message.text:
            # Indent extra lines, so a customer cannot fake an "Agent:" line
            text = message.text.replace("\n", "\n    ")
            lines.append(f"{names[message.type]}: {text}")
    return "\n".join(lines)


def build_tools(customer_id: int) -> list:
    """Create the tools for one customer. The AI never sees or chooses customer_id."""

    @tool
    def list_my_orders() -> list[dict]:
        """List all of the customer's orders."""
        with SessionLocal() as session:
            return orders.list_my_orders(session, customer_id)

    @tool
    def get_order_status(order_number: str) -> dict:
        """Get the status and delivery dates of one order."""
        with SessionLocal() as session:
            return orders.get_order_status(session, customer_id, order_number)

    @tool
    def check_return_eligibility(order_number: str) -> dict:
        """Check if one order can be returned, e.g. ORD-1001."""
        with SessionLocal() as session:
            return orders.check_return_eligibility(session, customer_id, order_number)

    @tool
    def create_support_ticket(
        category: Literal["delivery", "damaged_product", "payment", "refund", "other"],
        description: str,
    ) -> dict:
        """Save the customer's problem as a ticket for the support team."""
        with SessionLocal() as session:
            return tickets.create_support_ticket(session, customer_id, category, description)

    @tool
    def escalate_to_human(
        summary: str,
        messages: Annotated[list, InjectedState("messages")],  # added by LangGraph, not the AI
    ) -> dict:
        """Hand the customer over to the human support team. Summarize the problem and order."""
        with SessionLocal() as session:
            conversation = format_conversation(messages)
            return tickets.escalate_to_human(session, customer_id, summary, conversation)

    @tool
    def search_knowledge_base(question: str) -> list[dict]:
        """Search the store's policies and FAQ, e.g. refund time or payment methods."""
        return knowledge.search_knowledge_base(question)

    return [
        list_my_orders,
        get_order_status,
        check_return_eligibility,
        create_support_ticket,
        escalate_to_human,
        search_knowledge_base,
    ]


def build_agent(customer_id: int):
    tools = build_tools(customer_id)
    llm = ChatGoogleGenerativeAI(model=MODEL).bind_tools(tools)

    def call_model(state: MessagesState):
        reply = llm.invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])
        return {"messages": [reply]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # run a tool, or finish
    graph.add_edge("tools", "agent")
    return graph.compile()


def run_agent(customer_id: int, messages: list) -> list:
    """Send the chat to the agent and return all messages, with its answer last."""
    # recursion_limit stops the agent if it keeps calling tools
    result = build_agent(customer_id).invoke({"messages": messages}, {"recursion_limit": 12})
    return result["messages"]


if __name__ == "__main__":
    customer_id = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    messages = []
    print(f"Chatting as customer {customer_id}. Type 'exit' to stop.")

    while (text := input("\nYou: ").strip()) != "exit":
        if not text:
            continue
        messages.append({"role": "user", "content": text})
        messages = run_agent(customer_id, messages)
        print("Agent:", messages[-1].text)
