"""
Tool 3: Sentiment Analysis
Uses a dedicated ADK sentiment analysis agent to analyze sentiment for target person.
"""
from src.sentiment_agent import analyze_sentiment_for_person


def analyze_sentiment_for_person_tool(segments_json: str, target_person: str, youtube_url: str) -> str:
    """
    Uses a dedicated ADK sentiment analysis agent to analyze sentiment for target_person.
    The agent intelligently finds mentions and analyzes sentiment with full context understanding.
    
    Args:
        segments_json: JSON string containing transcribed word segments with timestamps
        target_person: Name of the person to analyze sentiment for
        youtube_url: Original YouTube video URL
        
    Returns:
        JSON string containing sentiment analysis report with mentions, scores, and reasoning
    """
    return analyze_sentiment_for_person(segments_json, target_person, youtube_url)

