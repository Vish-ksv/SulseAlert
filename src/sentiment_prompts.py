"""
Prompts for Sentiment Analysis Agent
Contains all prompt templates used for sentiment analysis.
"""


def get_sentiment_context_prompt(context_text: str, target_person: str) -> str:
    """
    Generates a prompt for analyzing sentiment of a specific context.
    
    Args:
        context_text: The text excerpt to analyze
        target_person: The target person's name
        
    Returns:
        Formatted prompt string
    """
    return f"""Analyze the sentiment towards "{target_person}" in the following text excerpt.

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


def get_agent_system_instruction() -> str:
    """
    Returns the system instruction for the Sentiment Analysis Agent.
    
    Returns:
        System instruction string for the ADK agent
    """
    return """You are a specialized Sentiment Analysis Agent. Your task is to analyze 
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


def get_agent_user_input(segments_json: str, target_person: str) -> str:
    """
    Generates the user input prompt for the sentiment analysis agent.
    
    Args:
        segments_json: JSON string containing transcribed word segments
        target_person: Name of the target person to analyze
        
    Returns:
        Formatted user input string
    """
    return (
        f"Analyze the sentiment towards '{target_person}' in the following transcribed video content.\n\n"
        f"Transcribed segments: {segments_json}\n\n"
        f"Find all mentions of '{target_person}' and analyze the sentiment of each mention, "
        f"considering context, sarcasm, irony, and indirect references. "
        f"Return the final analysis as a JSON object with a 'mentions' array."
    )

