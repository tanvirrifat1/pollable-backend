from datetime import timedelta
from django.db import models
from django.utils import timezone
from django.db.models import Count
from django.db.models import Q


class Poll(models.Model):
    PRIVACY_CHOICES = [
        ('everyone', 'Everyone'),
        ('only_following', 'Only Following'),
        ('link_only', 'Link Only'),
        ('only_me', 'Only Me'),
    ]
    user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='polls')
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to='poll_images/', blank=True, null=True)
    duration = models.IntegerField(default=0)  # Duration in minutes
    allow_comment = models.BooleanField(default=True)
    privacy = models.CharField(max_length=20, choices=PRIVACY_CHOICES, default='everyone')
    end_date = models.DateField(null=True, blank=True)
    is_anonymous = models.BooleanField(default=False)
    poll_of_the_day = models.BooleanField(default=False)
    is_draft = models.BooleanField(default=False)   
    # How many times the poll was shared from the app (POST /polls/<id>/share/)
    share_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)



    def save(self, *args, **kwargs):
        """
        Override the save method to automatically set the end_date based on the duration.
        If duration is greater than 0, calculate the end_date as current time + duration.
        """
        if self.duration > 0:
            self.end_date = (timezone.now() + timedelta(minutes=self.duration)).date()
        super().save(*args, **kwargs)

    def vote_count(self):
        """
        Helper method to count the number of votes for this poll.
        It filters the interactions related to this poll where the type is 'vote' and counts them.
        """
        return Poll.objects.annotate(votes=Count('interactions', filter=Q(interactions__type='vote'))).first().votes
    
    def react_count(self):
        """
        Helper method to count the number of reactions for this poll.
        It filters the interactions related to this poll where the type is 'react' and counts them.
        """
        return Poll.objects.annotate(reacts=Count('interactions', filter=Q(interactions__type='react'))).first().reacts
    
    def comment_count(self):
        """
        Helper method to count the number of comments for this poll.
        It filters the interactions related to this poll where the type is 'comment' and counts them.
        """
        return Poll.objects.annotate(comments=Count('interactions', filter=Q(interactions__type='comment'))).first().comments


    def all_topics(self):
        """
        Helper method to get all topics associated with this poll.
        It retrieves the related PollTopic objects and returns a list of their topic titles.
        """
        return [poll_topic.topic.title for poll_topic in self.poll_topics.all()]


    def create_topic(self, topics):
        """
        Helper method to create a topic for this poll.
        It creates a new PollTopic linking this poll to the given topic.
        """
        return PollTopic.objects.bulk_create([PollTopic(poll=self, topic=topic) for topic in topics])

    def create_vote(self, user, option, is_anonymous=False):
        """
        Helper method to create a vote interaction for this poll.
        It creates a new PollInteraction with type 'vote' for the given user and option.
        """
        return self.interactions.create(user=user, option=option, type='vote', is_anonymous=is_anonymous)
    
    def create_reaction(self, user, content, is_anonymous=False):
        """
        Helper method to create a reaction interaction for this poll.
        It creates a new PollInteraction with type 'react' for the given user and content.
        """
        return self.interactions.create(user=user, content=content, type='react', is_anonymous=is_anonymous)
    
    def create_comment(self, user, content, is_anonymous=False):
        """
        Helper method to create a comment interaction for this poll.
        It creates a new PollInteraction with type 'comment' for the given user and content.
        """
        return self.interactions.create(user=user, content=content, type='comment', is_anonymous=is_anonymous)
    
    def create_report(self, user, content):
        """
        Helper method to create a report interaction for this poll.
        It creates a new PollInteraction with type 'report' for the given user and content.
        """
        return self.interactions.create(user=user, content=content, type='report')
    
    def create_bookmark(self, user):
        """
        Helper method to create a bookmark interaction for this poll.
        It creates a new PollInteraction with type 'bookmark' for the given user.
        """
        return self.interactions.create(user=user, type='bookmark')

    def __str__(self):
        return f"{self.title} by {self.user.username}, ID: {self.id}"


class PollOption(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='options')
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to='option_images/', blank=True, null=True)

    def __str__(self):
        return f"{self.id}  {self.title} for {self.poll.title}"



class PollInteraction(models.Model):
    INTERACTION_TYPE_CHOICES = [
        ('react', 'React'),
        ('vote', 'Vote'),
        ('comment', 'Comment'),
        ('report', 'Report'),
        ('bookmark', 'Bookmark'),
    ]

    user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='interactions')
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='interactions')
    option = models.ForeignKey(PollOption, on_delete=models.CASCADE, null=True, blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True)
    type = models.CharField(max_length=20, choices=INTERACTION_TYPE_CHOICES)
    content = models.TextField(blank=True, null=True)
    is_anonymous = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        # Ensure a user can only have one interaction of a specific type for a given poll and option
        unique_together = ('user', 'poll', 'option', 'type')  

    def __str__(self):
        return f"{self.id} - Option: {self.option.id if self.option else 'None'} - {self.type} by {self.user.username} on {self.poll.title}"

class PollTag(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='tags')
    title = models.CharField(max_length=255)

    def __str__(self):
        return self.title
    
class PollTopic(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='poll_topics')
    topic = models.ForeignKey('Topic', on_delete=models.CASCADE, related_name='poll_topics')

    def __str__(self):
        return f"{self.poll.title} - {self.topic.title}"


class PollTagPeople(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='tagged_people')
    user = models.ForeignKey('accounts.CustomUser', on_delete=models.CASCADE, related_name='tagged_in_polls')
    is_approved = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} tagged in {self.poll.title}"
    
    


class Topic(models.Model):
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to='topic_images/', blank=True, null=True)

    def __str__(self):
        return f"{self.title} - {self.id}"
