import os
import datetime 
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage
from langchain.agents import create_agent 
from langchain_core.tools.retriever import create_retriever_tool

# Your custom tool
from database_tools import book_appointment_prod

# 1. API KEY SETUP
os.environ["OPENAI_API_KEY"] = "Your api key here" 

# 2. DYNAMIC DATE AWARENESS
# This gives the AI the exact calendar context it needs to calculate 'Wednesday'
today = datetime.datetime.now().strftime("%A, %B %d, %Y")

# 3. SETUP KNOWLEDGE (RAG)
embeddings = OpenAIEmbeddings()
vectorstore = Chroma(persist_directory="db/barbershop_db", embedding_function=embeddings)
retriever = vectorstore.as_retriever()

retriever_tool = create_retriever_tool(
    retriever,
    "search_barbershop_info",
    "Finds details about prices and services."
)

# 4. SETUP TOOLS & MODEL
tools = [retriever_tool, book_appointment_prod]
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# 5. INITIALIZE PRODUCTION AGENT
# We use f""" to allow multi-line instructions and variable injection
app = create_agent(
    model=llm,
    tools=tools,
    system_prompt=f"""You are a professional barbershop receptionist. 
TODAY'S DATE IS: {today}. 

STRICT RULES:
1. When a user mentions a day (like 'Wednesday'), calculate the EXACT date based on today being {today}.
2. Use 'search_barbershop_info' to check prices and service details BEFORE booking.
3. NEVER book an appointment until you have confirmed:
   - The EXACT Service requested (e.g., Haircut, Fade, Beard Trim).
   - The Customer's Name.
   - The Specific Barber (or 'any available').
   - The Specific Time.
4. Use 'book_appointment_prod' only after all the above are confirmed."""
)

# 6. TEST LOOP
if __name__ == "__main__":
    print(f"\n--- 💈 Barbershop AI Online (Today: {today}) 💈 ---")
    print("Type 'exit' to quit.\n")
    
    messages = []
    
    while True:
        user_input = input("Customer: ")
        if user_input.lower() in ['exit', 'quit']: break
        
        messages.append(HumanMessage(content=user_input))
        
        try:
            # The agent (CompiledStateGraph) processes the message list
            result = app.invoke({"messages": messages})
            
            ai_response = result["messages"][-1].content
            print(f"\nAI: {ai_response}\n")
            
            # Carry over the message history to keep the conversation flowing
            messages = result["messages"]
            
        except Exception as e:
            print(f"❌ Error: {e}")