import os
import gradio as gr
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma 
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import Tool
from langchain_classic.chains import RetrievalQA
from langchain_classic.indexes import index, SQLRecordManager
from langchain_classic.agents import AgentExecutor, create_openai_tools_agent

# 1. SETUP
os.environ["API_KEY"] = "Your API key here"
persist_directory = 'db/barbershop_db'
llm = ChatOpenAI(model_name="gpt-5-nano", temperature=0)
embeddings = OpenAIEmbeddings()

# 2. THE BRAIN: Sync your menu
db = Chroma(persist_directory=persist_directory, embedding_function=embeddings)
namespace = f"chroma/{persist_directory}"
record_manager = SQLRecordManager(namespace, db_url=f"sqlite:///{persist_directory}/record_manager.db")
record_manager.create_schema()

if not os.path.exists('./data'): os.makedirs('./data')
loader = DirectoryLoader('./data', glob="./*.md", loader_cls=TextLoader)
docs = loader.load()
text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
chunks = text_splitter.split_documents(docs)
index(chunks, record_manager, db, cleanup="full", source_id_key="source")

# 3. THE TOOLS
qa_chain = RetrievalQA.from_chain_type(llm=llm, chain_type="stuff", retriever=db.as_retriever())

def book_appointment_mock(details):
    return f"I've successfully booked your {details}. We look forward to seeing you!"

tools = [
    Tool(name="search_menu", func=qa_chain.invoke, description="Use this to check prices and services."),
    Tool(name="book_appointment", func=book_appointment_mock, description="Use this to confirm a booking once time and service are known.")
]

# 4. THE AGENT
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are the Hammer & Nails Receptionist. Use the search_menu tool to find prices. Use book_appointment to finalize bookings. Be professional and remember previous context."),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
])

agent = create_openai_tools_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

# 5. THE INTERFACE: Compatible with both Gradio 4 and 5
def chat_fn(message, history):
    langchain_history = []
    
    for turn in history:
        # Check if the history is in the old [user, ai] format or new dictionary format
        if isinstance(turn, dict):
            content = turn.get("content", "")
            if turn.get("role") == "user":
                langchain_history.append(HumanMessage(content=content))
            else:
                langchain_history.append(AIMessage(content=content))
        elif isinstance(turn, (list, tuple)):
            user_msg, ai_msg = turn
            langchain_history.append(HumanMessage(content=user_msg))
            langchain_history.append(AIMessage(content=ai_msg))
    
    response = agent_executor.invoke({"input": message, "chat_history": langchain_history})
    return response["output"]

app = gr.ChatInterface(
    fn=chat_fn, 
    title="💈 Hammer & Nails Agent",
    description="Ask about our services or book an appointment!"
)

if __name__ == "__main__":
    app.launch()