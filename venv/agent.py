import anthropic
import json
import os
from duckduckgo_search import DDGS
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")


class MultiToolAgent:
    def __init__(self, api_key):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.conversation_history = []
        self.notes_file = "notes.txt"
    
    def search_web(self, query):
        """Look for information on the Web"""
        try:
            print(f"   🔍 Searching the web for: {query}")
            with DDGS() as DDGS:
                results = DDGS.text(query, max_results=3)
                return json.dumps(results, ensure_ascii=False)
        except Exception as e:
            return f"An error occurred during web search: {str(e)}"
    
    def calculate(self, expression):
        """Perform calculations"""
        try:
            print(f"   🧮 Calculating: {expression}")
            safe_expr = expression.replace(" ", "")
            result = eval(safe_expr, {"__builtins__": {}}, {})
            return f"The result is: {result}"
        except Exception as e:
            return f"An error occurred during calculation: {str(e)}"
    
    def save_note(self, content):
        """Save note in a text file"""
        try:
            print(f"   📝 Saving note...")
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            with open(self.notes_file, "a", encoding="utf-8") as f:
                f.write(f"\n{'='*50}\n")
                f.write(f"[{timestamp}]\n")
                f.write(f"{content}\n")
            
            return f"Note saved successfully! ({timestamp})"
        except Exception as e:
            return f"Error saving the note: {str(e)}"
    
    def read_notes(self):
        """Read saved notes"""
        try:
            print(f"   📖 Reading notes...")
            
            if not os.path.exists(self.notes_file):
                return "No notes found. Save your first note!"
            
            with open(self.notes_file, "r", encoding="utf-8") as f:
                content = f.read()
            
            if not content.strip():
                return "Notes file is empty."
            
            return f"Your notes:\n{content}"
        except Exception as e:
            return f"Error reading notes: {str(e)}"
    
    def process_tool_call(self, tool_name, tool_input):
        """Execute the tools requested by the agent"""
        if tool_name == "web_search":
            return self.search_web(tool_input["query"])
        elif tool_name == "calculate":
            return self.calculate(tool_input["expression"])
        elif tool_name == "save_note":
            return self.save_note(tool_input["content"])
        elif tool_name == "read_notes":
            return self.read_notes()
        
        return "Tool not recognized."
    
    def run(self, user_message):
        """Run the agent with user input"""
        tools = [
            {
                "name": "web_search",
                "description": "Search for information on the web using DuckDuckGo. Use it when you need up-to-date information, news, or data you are unfamiliar with.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query"
                        }
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "calculate",
                "description": "Calculates mathematical expressions. Supports +, -, *, /, **, (), etc. Example: '2 + 2', '(10 * 5) / 2', '2 ** 8'",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "The mathematical expression to calculate"
                        }
                    },
                    "required": ["expression"]
                }
            },
            {
                "name": "save_note",
                "description": "Saves a note/annotation to a text file. Use when the user asks to save, annotate, or store some information.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "content": {
                            "type": "string",
                            "description": "The content of the note to be saved"
                        }
                    },
                    "required": ["content"]
                }
            },
            {
                "name": "read_notes",
                "description": "Reads all previously saved notes. Use when the user requests to view, read, or display the notes.",
                "input_schema": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        ]
        
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        while True:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                tools=tools,
                messages=self.conversation_history
            )
            
            if response.stop_reason == "end_turn":
                final_response = next(
                    (block.text for block in response.content if hasattr(block, "text")),
                    None
                )
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response.content
                })
                return final_response
            
            if response.stop_reason == "tool_use":
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response.content
                })
                
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        print(f"\n   🔧 Using tool: {block.name}")
                        result = self.process_tool_call(block.name, block.input)
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        })
                
                self.conversation_history.append({
                    "role": "user",
                    "content": tool_results
                })
                
                continue
            
            return "Error: unexpected stop_reason."


def main():
    print("=" * 70)
    print("    🤖 AI Multi-Tool Agent is running...")
    print("=" * 70)
    print("\n📋 Available tools: Web Search, Calculator, Save Note, Read Notes.\n")
    print("💡 Example commands:")
    print("   • 'Search the web for the latest news on AI advancements.'")
    print("   • 'Calculate the result of (25 + 75) / 2.'")
    print("   • 'Save a note: Meeting with the team at 3 PM tomorrow.'")
    print("   • 'Read my saved notes.'\n")
    print("✍️  Write 'exit' to quit the program.\n")
    print("=" * 70)
    
    # IMPORTANTE: Criar o agent AQUI!
    agent = MultiToolAgent(ANTHROPIC_API_KEY)
    
    while True:
        try:
            user_input = input("\n👤 You: ").strip()
            
            if user_input.lower() in ['sair', 'exit', 'quit']:
                print("\n👋 See you soon!")
                break
            
            if not user_input:
                continue
            
            print("\n🤖 Agent:", end=" ")
            response = agent.run(user_input)
            print(response)
            print("\n" + "-" * 70)
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    main()