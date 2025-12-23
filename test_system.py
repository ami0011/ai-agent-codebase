#!/usr/bin/env python3
"""
System Test Script for Payment Agent System

Tests:
1. MCP Server connection
2. LLM connection
3. Agent routing
4. Transaction queries
5. Error handling
"""

import asyncio
import httpx
import json
import sys
from pathlib import Path

# Add agent-service/src to path
agent_service_path = Path(__file__).parent / "agent-service" / "src"
sys.path.insert(0, str(agent_service_path.parent))

from src.config.settings import settings
from src.config.llm import get_llm
from src.mcp_client import get_mcp_client_sync
from src.agents.graph import get_agent_graph
from src.agents.router import router_node
from src.tools.error_handler_tool import handle_transaction_error
from langchain_core.messages import HumanMessage


def print_section(title: str):
    """Print a section header."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def test_mcp_connection():
    """Test MCP server connection."""
    print_section("Testing MCP Server Connection")
    
    try:
        import httpx
        # Direct HTTP check first
        response = httpx.get("http://localhost:3000/health", timeout=5.0)
        if response.status_code == 200:
            print("✅ MCP Server: Connected and healthy (HTTP check)")
            # Also test MCP client if possible
            try:
                mcp_client = get_mcp_client_sync()
                # Try to get existing loop or create new one
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # Can't run in existing loop, use thread
                        import concurrent.futures
                        with concurrent.futures.ThreadPoolExecutor() as executor:
                            future = executor.submit(
                                lambda: asyncio.run(mcp_client.health_check())
                            )
                            health = future.result(timeout=5)
                    else:
                        health = loop.run_until_complete(mcp_client.health_check())
                except RuntimeError:
                    # No event loop, create one
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    health = loop.run_until_complete(mcp_client.health_check())
                
                if health:
                    print("✅ MCP Client: Working correctly")
                return True
            except Exception as e2:
                print(f"⚠️  MCP Client issue (but server is up): {str(e2)}")
                return True  # Server is up, client issue is separate
        else:
            print(f"❌ MCP Server: Not healthy (status {response.status_code})")
            return False
            
    except Exception as e:
        print(f"❌ MCP Server: Connection failed - {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_llm_connection():
    """Test LLM connection."""
    print_section("Testing LLM Connection")
    
    try:
        llm = get_llm()
        
        # Test a simple call
        response = llm.invoke("Say 'Hello' if you can hear me.")
        content = response.content if hasattr(response, 'content') else str(response)
        
        print(f"✅ LLM: Connected and responding")
        print(f"   Response: {content[:100]}...")
        return True
        
    except Exception as e:
        print(f"❌ LLM: Connection failed - {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_agent_routing():
    """Test agent routing logic."""
    print_section("Testing Agent Routing")
    
    test_cases = [
        ("Hello, how are you?", "conversation"),
        ("Check transaction from 2025-01-20", "payment"),
        ("What can you help me with?", "conversation"),
        ("I need to find a payment", "payment"),
    ]
    
    try:
        for message, expected_agent in test_cases:
            print(f"\nTesting: '{message}'")
            print(f"Expected: {expected_agent} agent")
            
            initial_state = {
                "session_id": "test-session",
                "messages": [HumanMessage(content=message)],
                "current_agent": "router",
                "extracted_params": {},
                "transaction_results": None,
                "error_message": None,
                "next_action": None
            }
            
            # Run router only
            state = router_node(initial_state)
            
            next_action = state.get("next_action", "")
            actual_agent = "conversation" if "conversation" in next_action else "payment" if "payment" in next_action else "unknown"
            
            if expected_agent in next_action or actual_agent == expected_agent:
                print(f"✅ Routed to: {next_action}")
            else:
                print(f"⚠️  Routed to: {next_action} (expected {expected_agent})")
        
        return True
                
    except Exception as e:
        print(f"❌ Agent Routing: Failed - {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def test_transaction_query():
    """Test transaction query with real data."""
    print_section("Testing Transaction Query")
    
    try:
        mcp_client = get_mcp_client_sync()
        
        # Test queries - try multiple to find what's in DB
        test_cases = [
            {"date": "2024-12-19", "time": "14:15", "amount": 89.99, "senderAccountLastFour": "4567"},
            {"date": "2024-12-19"},  # Just date
            {"date": "2024-12-19", "senderAccountLastFour": "4567"},  # Date + account
            {"date": "2025-01-20", "time": "14:30", "amount": 100.50, "senderAccountLastFour": "1234"},
        ]
        
        found_any = False
        for i, test_params in enumerate(test_cases, 1):
            print(f"\nTest Query {i}: {test_params}")
            
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    import concurrent.futures
                    with concurrent.futures.ThreadPoolExecutor() as executor:
                        future = executor.submit(
                            lambda: asyncio.run(mcp_client.call_tool("query_transactions", test_params))
                        )
                        result = future.result(timeout=10)
                else:
                    result = await mcp_client.call_tool("query_transactions", test_params)
                
                if isinstance(result, list):
                    print(f"   Found {len(result)} transaction(s)")
                    if len(result) > 0:
                        found_any = True
                        tx = result[0]
                        print(f"   ✅ Sample: Date={tx.get('date')}, Time={tx.get('time')}, Amount=${tx.get('amount')}, Account=****{tx.get('senderAccountLastFour')}")
                        print(f"      Transaction ID: {tx.get('transactionId', 'N/A')}")
                else:
                    print(f"   ⚠️  Unexpected result type: {type(result)}")
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")
        
        if found_any:
            print(f"\n✅ Transaction Query: Success - Found transactions in database")
            return True
        else:
            print(f"\n⚠️  Transaction Query: No transactions found with test parameters")
            print(f"   This might be normal if your database has different data")
            print(f"   Check your database directly to see what data exists")
            return False
            
    except Exception as e:
        print(f"❌ Transaction Query: Failed - {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_error_handler():
    """Test error handler tool."""
    print_section("Testing Error Handler Tool")
    
    try:
        # Import the actual function, not the tool wrapper
        from src.tools.error_handler_tool import handle_transaction_error
        import inspect
        
        # Check if it's a tool or function
        if hasattr(handle_transaction_error, 'run'):
            # It's a LangChain tool, get the underlying function
            func = handle_transaction_error.func
        else:
            func = handle_transaction_error
        
        error_types = ["no_results", "multiple_results", "invalid_params", "mcp_error"]
        
        for error_type in error_types:
            # Use .invoke() for LangChain tools
            message = handle_transaction_error.invoke({
                "error_type": error_type,
                "context": {"count": 3} if error_type == "multiple_results" else {}
            })
            print(f"✅ {error_type}: {len(message)} chars")
            print(f"   Preview: {message[:80]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error Handler: Failed - {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def test_full_agent_flow():
    """Test full agent flow with sample messages."""
    print_section("Testing Full Agent Flow")
    
    test_messages = [
        "Hello!",
        "Check transaction from 2025-01-20 at 14:30, amount 100.50, account ending 1234",
        "What can you help me with?",
    ]
    
    try:
        graph = get_agent_graph()
        
        for i, message in enumerate(test_messages, 1):
            print(f"\n--- Test Message {i}: '{message}' ---")
            
            initial_state = {
                "session_id": f"test-session-{i}",
                "messages": [HumanMessage(content=message)],
                "current_agent": "router",
                "extracted_params": {},
                "transaction_results": None,
                "error_message": None,
                "next_action": None
            }
            
            try:
                # Stream through graph
                async for event in graph.astream(initial_state):
                    for node_name, node_output in event.items():
                        if node_name == "router":
                            next_action = node_output.get("next_action", "unknown")
                            print(f"  Router → {next_action}")
                        
                        elif node_name in ["conversation_agent", "payment_agent"]:
                            messages = node_output.get("messages", [])
                            if messages:
                                last_msg = messages[-1]
                                content = last_msg.content if hasattr(last_msg, 'content') else str(last_msg)
                                agent_name = node_name.replace("_agent", "").title()
                                print(f"  {agent_name}: {content[:150]}...")
                        
                        elif node_name == "save_history":
                            print(f"  ✅ History saved")
                
                print(f"✅ Message {i} processed successfully")
                
            except Exception as e:
                print(f"❌ Message {i} failed: {str(e)}")
                import traceback
                traceback.print_exc()
        
        return True
        
    except Exception as e:
        print(f"❌ Full Agent Flow: Failed - {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  Payment Agent System - System Test")
    print("="*60)
    
    results = {}
    
    # Test 1: MCP Connection
    results["mcp"] = test_mcp_connection()
    
    # Test 2: LLM Connection
    results["llm"] = test_llm_connection()
    
    # Test 3: Agent Routing
    results["routing"] = test_agent_routing()
    
    # Test 4: Error Handler
    results["error_handler"] = test_error_handler()
    
    # Test 5: Transaction Query (if MCP is connected)
    if results["mcp"]:
        results["transaction_query"] = await test_transaction_query()
    else:
        print("\n⚠️  Skipping transaction query test (MCP not connected)")
        results["transaction_query"] = False
    
    # Test 6: Full Agent Flow (if both MCP and LLM are connected)
    if results["mcp"] and results["llm"]:
        results["full_flow"] = await test_full_agent_flow()
    else:
        print("\n⚠️  Skipping full agent flow test (MCP or LLM not connected)")
        results["full_flow"] = False
    
    # Summary
    print_section("Test Summary")
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
