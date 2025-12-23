#!/usr/bin/env python3
"""
Payment Agent System - CLI Client

Terminal CLI client to interact with the FastAPI SSE endpoint.
Features:
- SSE streaming for real-time responses
- Colorized output
- Session management
- Command handling (/new, /quit)
"""

import requests
import sseclient
import json
import uuid
import os
from pathlib import Path
from colorama import Fore, Style, init
from dotenv import load_dotenv

# Initialize colorama
init(autoreset=True)

# Load environment variables
load_dotenv()

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
SESSION_FILE = Path.home() / ".payment-agent-session"


def load_session_id() -> str:
    """Load session ID from file or generate new one."""
    if SESSION_FILE.exists():
        try:
            with open(SESSION_FILE, 'r') as f:
                session_id = f.read().strip()
                if session_id:
                    return session_id
        except Exception:
            pass
    
    # Generate new session ID
    session_id = str(uuid.uuid4())
    save_session_id(session_id)
    return session_id


def save_session_id(session_id: str):
    """Save session ID to file."""
    try:
        with open(SESSION_FILE, 'w') as f:
            f.write(session_id)
    except Exception:
        pass


def print_banner():
    """Print welcome banner."""
    banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════════╗
║          Payment Agent System - CLI Client                   ║
║                                                              ║
║  Commands:                                                   ║
║    /new     - Start new session                             ║
║    /quit    - Exit application                              ║
╚══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""
    print(banner)


def send_message(session_id: str, message: str):
    """
    Send message to API and stream SSE responses.
    
    Args:
        session_id: Session identifier
        message: User message
    """
    url = f"{API_BASE_URL}/chat/stream"
    
    try:
        # Prepare request
        payload = {
            "sessionId": session_id,
            "message": message
        }
        
        # Send POST request with SSE streaming
        response = requests.post(
            url,
            json=payload,
            stream=True,
            headers={"Accept": "text/event-stream"},
            timeout=60
        )
        
        response.raise_for_status()
        
        # Parse SSE stream
        client = sseclient.SSEClient(response)
        
        current_agent = None
        accumulated_content = ""
        
        # events() is a method that returns an iterator
        for event in client.events():
            try:
                data = json.loads(event.data)
                event_type = data.get("type", "")
                content = data.get("content", "")
                agent = data.get("agent")
                
                # Update current agent
                if agent:
                    current_agent = agent
                
                # Handle different event types
                if event_type == "router":
                    if content and "Routing" in content:
                        print(f"{Fore.YELLOW}[Router] → {content}{Style.RESET_ALL}")
                
                elif event_type == "tool_call":
                    print(f"{Fore.MAGENTA}[{agent.title()} Agent] → {content}{Style.RESET_ALL}")
                
                elif event_type == "agent_response":
                    # Accumulate content for typing effect
                    if content:
                        accumulated_content = content
                        # Display with agent prefix
                        agent_label = f"[{agent.title()} Agent]" if agent else "[Agent]"
                        print(f"{Fore.GREEN}{agent_label}: {Style.RESET_ALL}", end="", flush=True)
                        # Print content with typing effect
                        print_content_with_typing(content, agent)
                
                elif event_type == "history_saved":
                    # Silent - don't display
                    pass
                
                elif event_type == "error":
                    print(f"{Fore.RED}[Error] {content}{Style.RESET_ALL}")
                
                elif event_type == "done":
                    # Stream complete
                    break
                    
            except json.JSONDecodeError:
                # Skip invalid JSON
                continue
            except Exception as e:
                print(f"{Fore.RED}[Error] Failed to process event: {str(e)}{Style.RESET_ALL}")
                break
        
        # Print final accumulated content if not already printed
        if accumulated_content and not any(char in accumulated_content for char in ["\n", "\r"]):
            print()  # New line after response
        
    except requests.exceptions.ConnectionError:
        print(f"{Fore.RED}[Error] Could not connect to server at {API_BASE_URL}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Make sure the FastAPI server is running.{Style.RESET_ALL}")
    
    except requests.exceptions.Timeout:
        print(f"{Fore.RED}[Error] Request timed out. The server may be busy.{Style.RESET_ALL}")
    
    except requests.exceptions.HTTPError as e:
        print(f"{Fore.RED}[Error] HTTP error: {e.response.status_code}{Style.RESET_ALL}")
        try:
            error_data = e.response.json()
            print(f"{Fore.RED}Details: {error_data.get('detail', 'Unknown error')}{Style.RESET_ALL}")
        except:
            pass
    
    except Exception as e:
        print(f"{Fore.RED}[Error] Unexpected error: {str(e)}{Style.RESET_ALL}")


def print_content_with_typing(content: str, agent: str = None):
    """
    Print content with typing effect.
    
    Args:
        content: Content to print
        agent: Agent name (optional)
    """
    # Simple printing (can be enhanced with actual typing effect)
    print(content)


def main():
    """Main CLI loop."""
    print_banner()
    
    # Load or generate session ID
    session_id = load_session_id()
    print(f"{Fore.WHITE}Session ID: {session_id}{Style.RESET_ALL}\n")
    
    # Main input loop
    while True:
        try:
            # Get user input
            user_input = input(f"{Fore.CYAN}You: {Style.RESET_ALL}").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.lower() in ["/quit", "/exit", "quit", "exit"]:
                print(f"{Fore.YELLOW}Goodbye!{Style.RESET_ALL}")
                break
            
            elif user_input.lower() == "/new":
                # Start new session
                session_id = str(uuid.uuid4())
                save_session_id(session_id)
                print(f"{Fore.GREEN}New session started: {session_id}{Style.RESET_ALL}\n")
                continue
            
            # Send message and stream response
            send_message(session_id, user_input)
            print()  # Empty line after response
            
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}Interrupted. Use /quit to exit.{Style.RESET_ALL}")
            continue
        
        except EOFError:
            print(f"\n{Fore.YELLOW}Goodbye!{Style.RESET_ALL}")
            break
        
        except Exception as e:
            print(f"{Fore.RED}[Error] {str(e)}{Style.RESET_ALL}")


if __name__ == "__main__":
    main()

