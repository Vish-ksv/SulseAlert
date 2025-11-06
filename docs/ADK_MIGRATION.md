# Google ADK Migration Guide

This project has been migrated from LangChain to Google ADK (Agent Development Kit) for better GCP integration and native support.

## What Changed

### Dependencies

**Removed:**
- `langchain`
- `langchain-google-vertexai`
- `vaderSentiment` (replaced by LLM-based sentiment)

**Added:**
- `google-adk` - Google Agent Development Kit

### Code Changes

#### Sentiment Agent (`src/sentiment_agent.py`)

**Before (LangChain):**
```python
from langchain_google_vertexai import VertexAI
from langchain.agents import AgentExecutor, create_json_chat_agent
from langchain.tools import tool

@tool("extract_mentions")
def extract_mentions(...):
    ...

agent = create_json_chat_agent(llm, tools, prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools)
```

**After (Google ADK):**
```python
from google.adk import Agent, Tool
from google.adk.tools import ToolContext
from google.adk.llms import VertexAILLM

@Tool(name="extract_mentions")
def extract_mentions_tool(tool_context: ToolContext, ...):
    ...

agent = Agent(
    name="SentimentAnalysisAgent",
    llm=llm,
    tools=tools,
    system_instruction="..."
)
```

#### Tools (`src/agent_tools_with_sentiment_agent.py`)

**Before:**
- Used `@tool` decorator from LangChain
- Tools were LangChain tool objects

**After:**
- Simple Python functions (no decorators needed for main workflow)
- ADK tools only used within the sentiment agent

## Benefits of Google ADK

1. **Native GCP Integration**
   - Built specifically for Google Cloud Platform
   - Better integration with Vertex AI
   - Optimized for GCP services

2. **Simpler API**
   - More straightforward agent creation
   - Less abstraction overhead
   - Direct access to GCP features

3. **Better Performance**
   - Optimized for GCP infrastructure
   - Reduced latency
   - Better resource utilization

4. **Future-Proof**
   - Actively developed by Google
   - Aligned with GCP roadmap
   - Better long-term support

## Migration Notes

### Tool Context

ADK tools receive `ToolContext` which provides:
- Session state management
- Access to other tools
- Context sharing between tools

### Agent Creation

ADK agents are created with:
- `name` - Agent identifier
- `llm` - LLM instance (VertexAILLM)
- `tools` - List of Tool objects
- `system_instruction` - System prompt

### Error Handling

The code includes fallback mechanisms:
- If ADK is not available, falls back to direct LLM calls
- Graceful degradation ensures the system continues to work

## Installation

```bash
pip install google-adk
```

Or install all dependencies:
```bash
pip install -r requirements.txt
```

## Environment Variables

Ensure these are set for ADK and the full workflow:
- `PROJECT_ID` - GCP project ID
- `REGION` - GCP region (default: us-central1)
- `GCS_BUCKET_NAME` - Google Cloud Storage bucket for audio files (required)
- `GEMINI_MODEL` - Model name (default: gemini-2.0-flash-exp)
- `OPENAI_API_KEY` - OpenAI API key for Whisper-1 transcription (required)
- `TARGET_PERSON` - Target person name for sentiment analysis

## Testing

After migration, test the sentiment agent:

```python
from src.sentiment_agent import analyze_sentiment_for_person

segments_json = '[...]'  # Your transcribed segments
target_person = "Elon Musk"
youtube_url = "https://youtube.com/watch?v=..."

result = analyze_sentiment_for_person(segments_json, target_person, youtube_url)
```

## Troubleshooting

### Import Errors

If you see `Import "google.adk" could not be resolved`:
1. Install ADK: `pip install google-adk`
2. Verify installation: `python -c "import google.adk; print('OK')"`

### Agent Creation Errors

If agent creation fails:
1. Check `PROJECT_ID` is set
2. Verify Vertex AI API is enabled
3. Check IAM permissions

### Fallback Mode

If ADK is not available, the code will automatically fall back to direct LLM calls. This ensures the system continues to work but without agent capabilities.

## References

- [Google ADK Documentation](https://github.com/google/adk-docs)
- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)

