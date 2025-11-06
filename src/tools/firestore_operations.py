"""
Common Firestore Operations
Centralized module for all Firestore database operations (add, get, update, delete).
"""
import datetime
import json
import logging
from typing import Dict, Any, Optional, List
from firebase_admin import firestore, initialize_app

# --- Firebase Initialization ---
try:
    initialize_app()
except ValueError:
    pass  # App already initialized

DB = firestore.client()
logger = logging.getLogger(__name__)


# --- Generic CRUD Operations ---

def add_document(collection_name: str, data: Dict[str, Any]) -> str:
    """
    Adds a document to a Firestore collection.
    
    Args:
        collection_name: Name of the Firestore collection
        data: Dictionary containing document data
        
    Returns:
        Document ID of the created document
    """
    try:
        doc_ref = DB.collection(collection_name).add(data)
        doc_id = doc_ref[1].id
        logger.info(f"Document added to '{collection_name}' with ID: {doc_id}")
        return doc_id
    except Exception as e:
        logger.error(f"Failed to add document to '{collection_name}': {e}", exc_info=True)
        raise


def get_document(collection_name: str, document_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves a document from a Firestore collection.
    
    Args:
        collection_name: Name of the Firestore collection
        document_id: ID of the document to retrieve
        
    Returns:
        Document data as dictionary, or None if not found
    """
    try:
        doc_ref = DB.collection(collection_name).document(document_id)
        doc = doc_ref.get()
        
        if doc.exists:
            data = doc.to_dict()
            data['id'] = doc.id
            return data
        else:
            logger.warning(f"Document {document_id} not found in '{collection_name}'")
            return None
    except Exception as e:
        logger.error(f"Failed to get document from '{collection_name}': {e}", exc_info=True)
        raise


def update_document(collection_name: str, document_id: str, data: Dict[str, Any]) -> bool:
    """
    Updates a document in a Firestore collection.
    
    Args:
        collection_name: Name of the Firestore collection
        document_id: ID of the document to update
        data: Dictionary containing fields to update
        
    Returns:
        True if update successful, False otherwise
    """
    try:
        doc_ref = DB.collection(collection_name).document(document_id)
        doc_ref.update(data)
        logger.info(f"Document {document_id} updated in '{collection_name}'")
        return True
    except Exception as e:
        logger.error(f"Failed to update document in '{collection_name}': {e}", exc_info=True)
        raise


def delete_document(collection_name: str, document_id: str) -> bool:
    """
    Deletes a document from a Firestore collection.
    
    Args:
        collection_name: Name of the Firestore collection
        document_id: ID of the document to delete
        
    Returns:
        True if deletion successful, False otherwise
    """
    try:
        doc_ref = DB.collection(collection_name).document(document_id)
        doc_ref.delete()
        logger.info(f"Document {document_id} deleted from '{collection_name}'")
        return True
    except Exception as e:
        logger.error(f"Failed to delete document from '{collection_name}': {e}", exc_info=True)
        raise


def query_collection(
    collection_name: str,
    filters: Optional[List[tuple]] = None,
    order_by: Optional[str] = None,
    limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Queries a Firestore collection with optional filters, ordering, and limit.
    
    Args:
        collection_name: Name of the Firestore collection
        filters: List of tuples (field, operator, value) for filtering
                e.g., [('status', '==', 'active'), ('age', '>', 18)]
        order_by: Field name to order by
        limit: Maximum number of documents to return
        
    Returns:
        List of documents as dictionaries
    """
    try:
        query = DB.collection(collection_name)
        
        # Apply filters
        if filters:
            for field, operator, value in filters:
                query = query.where(field, operator, value)
        
        # Apply ordering
        if order_by:
            query = query.order_by(order_by)
        
        # Apply limit
        if limit:
            query = query.limit(limit)
        
        docs = query.stream()
        results = []
        for doc in docs:
            data = doc.to_dict()
            data['id'] = doc.id
            results.append(data)
        
        logger.info(f"Queried '{collection_name}': {len(results)} documents found")
        return results
    except Exception as e:
        logger.error(f"Failed to query collection '{collection_name}': {e}", exc_info=True)
        raise


# --- Collection-Specific Operations ---

def add_audio_metadata(
    channel_id: str,
    youtube_url: str,
    target_person: str,
    audio_file_name: str,
    timestamp: datetime.datetime
) -> str:
    """
    Adds audio file metadata to the 'youtube_audio_files' collection.
    
    Args:
        channel_id: YouTube channel ID
        youtube_url: Original YouTube video URL
        target_person: Target person name for analysis
        audio_file_name: Name of the audio file in GCS
        timestamp: Timestamp when the audio was processed
        
    Returns:
        Document ID of the created document
    """
    audio_metadata = {
        "channel_id": channel_id,
        "youtube_url": youtube_url,
        "target_person": target_person,
        "audio_file_name": audio_file_name,
        "timestamp": timestamp,
        "created_at": datetime.datetime.now(),
        "transcribed_text": None,  # Will be updated after transcription
        "transcription_status": "pending"
    }
    
    doc_id = add_document('youtube_audio_files', audio_metadata)
    return doc_id


def update_audio_metadata_with_transcription(document_id: str, transcribed_text: str) -> bool:
    """
    Updates audio metadata document with transcribed text.
    
    Args:
        document_id: Firestore document ID of the audio metadata
        transcribed_text: Full transcribed text from the audio
        
    Returns:
        True if update successful
    """
    update_data = {
        "transcribed_text": transcribed_text,
        "transcription_status": "completed",
        "transcription_updated_at": datetime.datetime.now()
    }
    
    return update_document('youtube_audio_files', document_id, update_data)


def add_sentiment_report(report_json: str) -> str:
    """
    Adds a sentiment analysis report to the 'youtube_sentiment_reports' collection.
    
    Args:
        report_json: JSON string containing the complete sentiment analysis report
        
    Returns:
        Document ID of the created document
    """
    report = json.loads(report_json)
    
    # Cleanup date format for Firestore
    if isinstance(report.get('analysis_date'), str):
        report['analysis_date'] = datetime.datetime.fromisoformat(report['analysis_date'])
    
    doc_id = add_document('youtube_sentiment_reports', report)
    return doc_id


def get_audio_metadata_by_url(youtube_url: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves audio metadata by YouTube URL.
    
    Args:
        youtube_url: YouTube video URL to search for
        
    Returns:
        Audio metadata document or None if not found
    """
    results = query_collection(
        'youtube_audio_files',
        filters=[('youtube_url', '==', youtube_url)],
        order_by='created_at',
        limit=1
    )
    return results[0] if results else None


def get_sentiment_report_by_url(youtube_url: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves sentiment analysis report by YouTube URL.
    
    Args:
        youtube_url: YouTube video URL to search for
        
    Returns:
        Sentiment report document or None if not found
    """
    results = query_collection(
        'youtube_sentiment_reports',
        filters=[('youtube_url', '==', youtube_url)],
        order_by='analysis_date',
        limit=1
    )
    return results[0] if results else None


def get_audio_files_by_channel(channel_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Retrieves all audio files for a specific channel.
    
    Args:
        channel_id: YouTube channel ID
        limit: Maximum number of documents to return
        
    Returns:
        List of audio metadata documents
    """
    return query_collection(
        'youtube_audio_files',
        filters=[('channel_id', '==', channel_id)],
        order_by='created_at',
        limit=limit
    )


def get_sentiment_reports_by_person(target_person: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Retrieves all sentiment reports for a specific target person.
    
    Args:
        target_person: Target person name
        limit: Maximum number of documents to return
        
    Returns:
        List of sentiment report documents
    """
    return query_collection(
        'youtube_sentiment_reports',
        filters=[('target_person', '==', target_person)],
        order_by='analysis_date',
        limit=limit
    )


def delete_audio_metadata(document_id: str) -> bool:
    """
    Deletes audio metadata document.
    
    Args:
        document_id: Document ID to delete
        
    Returns:
        True if deletion successful
    """
    return delete_document('youtube_audio_files', document_id)


def delete_sentiment_report(document_id: str) -> bool:
    """
    Deletes sentiment analysis report document.
    
    Args:
        document_id: Document ID to delete
        
    Returns:
        True if deletion successful
    """
    return delete_document('youtube_sentiment_reports', document_id)


def log_analysis_report(report_json: str) -> str:
    """
    Logs the full analysis JSON report to the 'youtube_sentiment_reports' Firestore collection.
    This is a convenience wrapper around add_sentiment_report() that returns a formatted message.
    
    Args:
        report_json: JSON string containing the complete sentiment analysis report
        
    Returns:
        Success message with Firestore document ID
    """
    doc_id = add_sentiment_report(report_json)
    return f"Analysis logged to Firestore with Document ID: {doc_id}. Final step complete."

