from app.agents.support_agent import build_tools


def test_ai_cannot_choose_the_customer():
    for tool in build_tools(customer_id=1):
        assert "customer_id" not in tool.args
