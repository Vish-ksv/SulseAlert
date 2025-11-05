from langchain_google_vertexai import VertexAI
from langchain.agents import AgentExecutor, create_json_chat_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from src.agent_tools import download_transcribe_audio, analyze_sentiment_for_person, log_analysis_report
from flask import Flask, request, jsonify
import os

# --- Agent Initialization ---
llm = VertexAI(
    model_name="gemini-2.5-pro", 
    temperature=0.0
)

tools = [download_transcribe_audio, analyze_sentiment_for_person, log_analysis_report]

system_prompt = (
    "You are a sophisticated Agentic Workflow Orchestrator named SulseAlert. Your task is to process a YouTube URL "
    "to find the sentiment for a specific person. Follow these steps strictly:\n"
    "1. Use the 'download_transcribe_audio' tool first, passing the youtube_url as the only argument.\n"
    "2. Pass the JSON output from the first tool to the 'analyze_sentiment_for_person' tool, along with the target_person and youtube_url.\n"
    "3. Pass the final JSON report from the second tool to the 'log_analysis_report' tool.\n"
    "4. Do not perform any analysis yourself. Rely entirely on the tools.\n"
    "5. The final output must be the result of the log_analysis_report tool."
)

prompt = ChatPromptTemplate.from_messages([("system", system_prompt), MessagesPlaceholder("chat_history", optional=True), ("human", "{input}"), MessagesPlaceholder("agent_scratchpad"),])
agent = create_json_chat_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)

# --- Flask App Endpoint ---
app = Flask(__name__)

@app.route('/', methods=['POST'])
def run_agent_workflow():
    """Endpoint called by the WebSub Trigger Cloud Function."""
    try:
        data = request.get_json()
        youtube_url = data['youtube_url']
        target_person = data['target_person']
        
        user_input = (
            f"Analyze the YouTube video at URL: {youtube_url} "
            f"for the sentiment regarding the person: {target_person}."
        )
        
        # Execute the Agent
        result = agent_executor.invoke({"input": user_input})
        
        return jsonify({"status": "SUCCESS", "agent_output": result['output']}), 200

    except Exception as e:
        print(f"Agent Execution Error: {e}")
        return jsonify({"status": "ERROR", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))