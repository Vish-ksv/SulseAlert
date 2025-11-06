"""
Dedicated Sentiment Analysis Agent using Google ADK with VertexAI Gemini.
This agent specializes in analyzing sentiment towards a target person in transcribed text.
"""
import json
import datetime
import os
from typing import Dict, Any

# Google ADK imports
try:
    from google.adk import Agent, Tool
    from google.adk.tools import ToolContext
    from google.adk.llms import VertexAILLM
    ADK_AVAILABLE = True
except ImportError:
    # Fallback if ADK not available
    ADK_AVAILABLE = False
    print("Warning: Google ADK not installed. Install with: pip install google-adk")


# --- Sentiment Analysis Tools ---

def extract_mentions(segments_json: str, target_person: str) -> Dict[str, Any]:
    """
    Extracts all mentions of the target person from transcribed segments.
    Returns segments with mentions and their surrounding context.
    """
    segments = json.loads(segments_json)
    mentions = []
    
    # Find all segments that mention the target person
    for i, word_data in enumerate(segments):
        word = word_data['word']
        
        # Check if target person is mentioned (can be split across words)
        if target_person.lower() in word.lower() or any(
            target_person.lower() in segments[j]['word'].lower() 
            for j in range(max(0, i-2), min(len(segments), i+3))
        ):
            # Extract context window (20 words before/after)
            start_index = max(0, i - 20)
            end_index = min(len(segments), i + 20)
            context_segments = segments[start_index:end_index]
            
            mentions.append({
                "mention_index": i,
                "time_seconds": word_data['start_time_sec'],
                "context_segments": context_segments,
                "context_text": " ".join([w['word'] for w in context_segments])
            })
    
    return {
        "mentions": mentions,
        "total_count": len(mentions),
        "target_person": target_person
    }


def analyze_sentiment_context(
    context_text: str,
    target_person: str,
    time_seconds: float,
    llm: Any = None
) -> Dict[str, Any]:
    """
    Analyzes sentiment of a specific context mentioning the target person.
    Uses LLM to understand sarcasm, irony, negation, and complex language.
    """
    prompt = f"""Analyze the sentiment towards "{target_person}" in the following text excerpt.

Text: "{context_text}"

Consider:
- Direct mentions vs indirect references (pronouns, titles)
- Sarcasm, irony, or humor
- Negation (e.g., "not great" is negative)
- Context and tone
- Overall meaning, not just individual words
- Comparisons or relative statements

Provide analysis in JSON format:
{{
    "sentiment": "positive" | "negative" | "neutral" | "mixed",
    "score": <float between -1.0 (very negative) and 1.0 (very positive)>,
    "confidence": <float between 0.0 and 1.0>,
    "reasoning": "<brief explanation of why this sentiment, including specific phrases>",
    "key_phrases": ["<phrase1>", "<phrase2>"],
    "tone": "sarcastic" | "sincere" | "neutral" | "critical" | "praising"
}}
"""
    
    try:
        if llm is None:
            # Initialize LLM if not provided
            if ADK_AVAILABLE:
                llm = VertexAILLM(
                    model_name=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash-exp"),
                    temperature=0.0,
                    project_id=os.environ.get("PROJECT_ID"),
                    location=os.environ.get("REGION", "us-central1")
                )
            else:
                raise ImportError("Google ADK not available")
        
        # Use ADK LLM to generate response
        response = llm.generate(prompt)
        response_text = response.text if hasattr(response, 'text') else str(response)
        
        # Extract JSON from response
        if "```json" in response_text:
            json_start = response_text.find("```json") + 7
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        elif "```" in response_text:
            json_start = response_text.find("```") + 3
            json_end = response_text.find("```", json_start)
            response_text = response_text[json_start:json_end].strip()
        
        sentiment_data = json.loads(response_text)
        
        # Ensure score is set
        if 'score' not in sentiment_data or sentiment_data['score'] == 0.0:
            sentiment_label = sentiment_data.get('sentiment', 'neutral').lower()
            if sentiment_label == 'positive':
                sentiment_data['score'] = 0.7
            elif sentiment_label == 'negative':
                sentiment_data['score'] = -0.7
            elif sentiment_label == 'mixed':
                sentiment_data['score'] = 0.0
            else:
                sentiment_data['score'] = 0.0
        
        sentiment_data['time_seconds'] = time_seconds
        return sentiment_data
        
    except Exception as e:
        print(f"Sentiment analysis error: {e}")
        return {
            "sentiment": "neutral",
            "score": 0.0,
            "confidence": 0.0,
            "reasoning": f"Error: {str(e)}",
            "key_phrases": [],
            "tone": "neutral",
            "time_seconds": time_seconds
        }


# --- ADK Tool Definitions ---

if ADK_AVAILABLE:
    @Tool(
        name="extract_mentions",
        description="Extracts all mentions of the target person from transcribed segments with context."
    )
    def extract_mentions_tool(tool_context: ToolContext, segments_json: str, target_person: str) -> Dict[str, Any]:
        """ADK tool wrapper for extract_mentions."""
        return extract_mentions(segments_json, target_person)

    @Tool(
        name="analyze_sentiment_context",
        description="Analyzes sentiment of a specific context mentioning the target person using LLM."
    )
    def analyze_sentiment_context_tool(
        tool_context: ToolContext,
        context_text: str,
        target_person: str,
        time_seconds: float
    ) -> Dict[str, Any]:
        """ADK tool wrapper for analyze_sentiment_context."""
        # Get LLM from context or create new one
        llm = getattr(tool_context, 'llm', None)
        return analyze_sentiment_context(context_text, target_person, time_seconds, llm)


# --- Sentiment Analysis Agent Setup ---

def create_sentiment_agent():
    """Creates and returns a Google ADK sentiment analysis agent."""
    if not ADK_AVAILABLE:
        raise ImportError("Google ADK is required. Install with: pip install google-adk")
    
    # Initialize LLM
    llm = VertexAILLM(
        model_name=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        temperature=0.0,
        project_id=os.environ.get("PROJECT_ID"),
        location=os.environ.get("REGION", "us-central1")
    )
    
    # Create tools list
    tools = [extract_mentions_tool, analyze_sentiment_context_tool]
    
    # Create agent
    agent = Agent(
        name="SentimentAnalysisAgent",
        llm=llm,
        tools=tools,
        system_instruction="""You are a specialized Sentiment Analysis Agent. Your task is to analyze 
sentiment towards a specific person mentioned in transcribed video content.

Follow these steps:
1. Use 'extract_mentions' tool to find all mentions of the target person in the transcribed segments.
2. For each mention found, use 'analyze_sentiment_context' to analyze the sentiment of that specific context.
3. Consider the full context, including sarcasm, irony, negation, and indirect references.
4. After analyzing all mentions, compile the results into a JSON report with this structure:
   {
     "mentions": [
       {
         "time_seconds": <float>,
         "sentiment": "positive" | "negative" | "neutral" | "mixed",
         "score": <float -1.0 to 1.0>,
         "confidence": <float 0.0 to 1.0>,
         "reasoning": "<explanation>",
         "key_phrases": ["<phrase1>", "<phrase2>"],
         "tone": "<tone>",
         "context": "<context text>"
       }
     ]
   }
5. Return ONLY valid JSON, no additional text."""
    )
    
    return agent


# --- Main Sentiment Analysis Function ---

def analyze_sentiment_for_person(segments_json: str, target_person: str, youtube_url: str) -> str:
    """
    Main function that uses the ADK sentiment analysis agent to analyze transcribed segments.
    This agent intelligently finds mentions and analyzes sentiment with full context understanding.
    """
    if not ADK_AVAILABLE:
        # Fallback to direct analysis if ADK not available
        return _analyze_without_agent(segments_json, target_person, youtube_url)
    
    try:
        # Create agent
        agent = create_sentiment_agent()
        
        # Create user input
        user_input = (
            f"Analyze the sentiment towards '{target_person}' in the following transcribed video content.\n\n"
            f"Transcribed segments: {segments_json}\n\n"
            f"Find all mentions of '{target_person}' and analyze the sentiment of each mention, "
            f"considering context, sarcasm, irony, and indirect references. "
            f"Return the final analysis as a JSON object with a 'mentions' array."
        )
        
        # Execute agent
        result = agent.run(user_input)
        
        # Parse agent output
        agent_output = result.output if hasattr(result, 'output') else str(result)
        
        # Extract JSON from output
        parsed_data = None
        try:
            if "```json" in agent_output:
                json_start = agent_output.find("```json") + 7
                json_end = agent_output.find("```", json_start)
                json_text = agent_output[json_start:json_end].strip()
            elif "```" in agent_output:
                json_start = agent_output.find("```") + 3
                json_end = agent_output.find("```", json_start)
                json_text = agent_output[json_start:json_end].strip()
            elif "{" in agent_output and "}" in agent_output:
                json_start = agent_output.find("{")
                json_end = agent_output.rfind("}") + 1
                json_text = agent_output[json_start:json_end]
            else:
                json_text = agent_output.strip()
            
            parsed_data = json.loads(json_text)
        except json.JSONDecodeError as e:
            print(f"Failed to parse agent output as JSON: {e}")
            print(f"Agent output: {agent_output[:500]}")
        
        # Create final report from parsed data
        if parsed_data and isinstance(parsed_data, dict):
            mentions = parsed_data.get('mentions', [])
            
            # Format mentions
            formatted_mentions = []
            for mention in mentions:
                if isinstance(mention, dict):
                    formatted_mention = {
                        "time_seconds": mention.get('time_seconds', 0),
                        "youtube_link": f"{youtube_url}&t={int(mention.get('time_seconds', 0))}s",
                        "sentiment_score": float(mention.get('score', 0.0)),
                        "sentiment_label": mention.get('sentiment', 'neutral'),
                        "confidence": float(mention.get('confidence', 0.5)),
                        "reasoning": mention.get('reasoning', ''),
                        "key_phrases": mention.get('key_phrases', []),
                        "tone": mention.get('tone', 'neutral'),
                        "context": mention.get('context', '')
                    }
                    formatted_mentions.append(formatted_mention)
            
            return json.dumps(create_final_report(formatted_mentions, target_person, youtube_url))
        else:
            return create_fallback_report(agent_output, target_person, youtube_url)
        
    except Exception as e:
        print(f"Sentiment agent execution error: {e}")
        import traceback
        traceback.print_exc()
        return json.dumps({
            "analysis_date": datetime.datetime.now().isoformat(),
            "original_youtube_url": youtube_url,
            "target_person": target_person,
            "average_score": 0.0,
            "total_mentions": 0,
            "analysis_method": "ADK Agent (Gemini Flash)",
            "error": str(e),
            "mentions": []
        })


def _analyze_without_agent(segments_json: str, target_person: str, youtube_url: str) -> str:
    """Fallback analysis without agent (direct LLM calls)."""
    # Initialize LLM directly
    llm = VertexAILLM(
        model_name=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        temperature=0.0,
        project_id=os.environ.get("PROJECT_ID"),
        location=os.environ.get("REGION", "us-central1")
    )
    
    # Extract mentions
    mentions_data = extract_mentions(segments_json, target_person)
    mentions_list = mentions_data.get('mentions', [])
    
    # Analyze each mention
    formatted_mentions = []
    for mention_data in mentions_list:
        context_text = mention_data.get('context_text', '')
        time_seconds = mention_data.get('time_seconds', 0)
        
        sentiment_data = analyze_sentiment_context(context_text, target_person, time_seconds, llm)
        
        formatted_mention = {
            "time_seconds": time_seconds,
            "youtube_link": f"{youtube_url}&t={int(time_seconds)}s",
            "sentiment_score": float(sentiment_data.get('score', 0.0)),
            "sentiment_label": sentiment_data.get('sentiment', 'neutral'),
            "confidence": float(sentiment_data.get('confidence', 0.5)),
            "reasoning": sentiment_data.get('reasoning', ''),
            "key_phrases": sentiment_data.get('key_phrases', []),
            "tone": sentiment_data.get('tone', 'neutral'),
            "context": context_text
        }
        formatted_mentions.append(formatted_mention)
    
    return json.dumps(create_final_report(formatted_mentions, target_person, youtube_url))


def create_final_report(mentions: list, target_person: str, youtube_url: str) -> dict:
    """Creates final report from formatted mentions list."""
    if not mentions:
        avg_score = 0.0
    else:
        scores = [m.get('sentiment_score', 0.0) for m in mentions]
        avg_score = sum(scores) / len(scores) if scores else 0.0
    
    return {
        "analysis_date": datetime.datetime.now().isoformat(),
        "original_youtube_url": youtube_url,
        "target_person": target_person,
        "average_score": avg_score,
        "total_mentions": len(mentions),
        "analysis_method": "ADK Agent (Gemini Flash)",
        "mentions": mentions
    }


def create_fallback_report(agent_output: str, target_person: str, youtube_url: str) -> str:
    """Fallback report when JSON parsing fails."""
    return json.dumps({
        "analysis_date": datetime.datetime.now().isoformat(),
        "original_youtube_url": youtube_url,
        "target_person": target_person,
        "average_score": 0.0,
        "total_mentions": 0,
        "analysis_method": "ADK Agent (Gemini Flash)",
        "agent_output": agent_output,
        "mentions": []
    })
