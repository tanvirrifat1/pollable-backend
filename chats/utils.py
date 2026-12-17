from django.db.models import Q
from .models import MessageRequest
from social.models import UserRelationship


def check_can_message_freely(sender, receiver):
    """
    Check if sender can message receiver without a request.
    Returns True if:
    - They follow each other
    - They've already exchanged messages
    """
    # Check if they follow each other (either direction)
    follows = UserRelationship.objects.filter(
        Q(sender=sender, receiver=receiver, type='follow', status='accepted') |
        Q(sender=receiver, receiver=sender, type='follow', status='accepted') | 
        Q(sender=sender, receiver=receiver, type='follow', status='active') |
        Q(sender=receiver, receiver=sender, type='follow', status='active'),
        type='follow'
    ).exists()
    
    if follows:
        return True
    
    # Check if they've already exchanged messages
    message_request = MessageRequest.objects.filter(
        Q(sender=sender, receiver=receiver) | Q(sender=receiver, receiver=sender),
        status='accepted',
        has_messaged=True
    ).first()
    
    return message_request is not None


def get_or_create_message_request(sender, receiver, chat_room=None):
    """
    Get or create a message request between sender and receiver.
    Returns:
    - (message_request, created, should_auto_accept)
    """
    # Check if sender can message freely (follows or already messaged)
    if check_can_message_freely(sender, receiver):
        return None, False, True
    
    # Check if a request already exists from sender to receiver
    message_request = MessageRequest.objects.filter(
        sender=sender,
        receiver=receiver
    ).first()
    
    if message_request:
        return message_request, False, False
    
    # Check if a reciprocal request exists (receiver to sender)
    # If it does, prevent creating a new request in the opposite direction
    reciprocal_request = MessageRequest.objects.filter(
        sender=receiver,
        receiver=sender
    ).first()
    
    if reciprocal_request:
        # Reciprocal request exists, don't create a new one
        return reciprocal_request, False, False
    
    # Create a new message request
    message_request = MessageRequest.objects.create(
        sender=sender,
        receiver=receiver,
        chat_room=chat_room,
        status='pending'
    )
    
    return message_request, True, False


def handle_message_sent(sender, receiver, chat_room):
    """
    Handle logic when a message is sent.
    Updates message request status and tracking.
    """
    # Check if sender can message freely
    if check_can_message_freely(sender, receiver):
        return None, False
    
    # Try to get or create message request
    message_request, created, should_auto_accept = get_or_create_message_request(
        sender, receiver, chat_room
    )
    
    # If can message freely, return None (no request needed)
    if should_auto_accept and message_request is None:
        return None, False
    
    # Mark has_messaged as True
    if message_request:
        message_request.has_messaged = True
        
        # Auto-accept if they've messaged back and forth
        if message_request.status == 'pending' and message_request.sender != sender:
            message_request.status = 'accepted'
        
        message_request.save()
    
    return message_request, created


def prevent_reciprocal_request(sender, receiver):
    """
    Check if a reciprocal request exists.
    Returns the existing request if it does, None otherwise.
    """
    return MessageRequest.objects.filter(
        sender=receiver,
        receiver=sender
    ).first()
