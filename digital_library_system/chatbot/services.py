import os

from django.conf import settings
from openai import OpenAI

from resources.models import AcademicResource
from resources.search import semantic_search

from .models import Conversation, Message


SYSTEM_PROMPT = """You are the Intelligent Librarian for a single institution's academic digital library.
Answer only from the resource context supplied by the application. Do not invent titles, authors,
files, availability, or institutional policies. If the context does not support an answer, say that
no relevant resource was found and suggest a broader search. Help the student identify resources,
explain why they match, and point to the exact resource title. Keep answers concise and clear.
"""


def retrieve_resources(question, limit=6):
    ids = semantic_search(question, limit=limit)
    if ids is None:
        resources = AcademicResource.objects.filter(
            title__icontains=question
        )[:limit]
    else:
        resources_by_id = AcademicResource.objects.in_bulk(ids)
        resources = [resources_by_id[resource_id] for resource_id in ids if resource_id in resources_by_id]
    return resources


def context_for(resources):
    if not resources:
        return "No matching resources were retrieved from the library index."
    return "\n\n".join(
        f"Resource {position}: {resource.title}\n"
        f"Author: {resource.author or 'Not listed'}\n"
        f"Category: {resource.get_category_display()}\n"
        f"Description: {resource.description or 'No description provided.'}"
        for position, resource in enumerate(resources, start=1)
    )


def fallback_reply(resources):
    if not resources:
        return "No relevant resource was found in the library. Try a broader topic or a different keyword."
    titles = ", ".join(resource.title for resource in resources[:3])
    return f"I found these relevant library resources: {titles}. Open a resource to review its details and file."


def ask_librarian(question, conversation=None):
    resources = retrieve_resources(question)
    context = context_for(resources)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return fallback_reply(resources), resources

    history = []
    if conversation:
        recent_messages = list(conversation.messages.order_by("-created_at")[:10])[::-1]
        history = [{"role": message.role, "content": message.content} for message in recent_messages]
    client = OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1"))
    response = client.chat.completions.create(
        model=os.getenv("CHATBOT_MODEL", "gpt-5-mini"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": f"Library resource context:\n{context}\n\nStudent question: {question}"},
        ],
        max_completion_tokens=700,
    )
    answer = response.choices[0].message.content or fallback_reply(resources)
    return answer, resources


def save_exchange(student, question, answer, conversation=None):
    conversation = conversation or Conversation.objects.create(student=student)
    Message.objects.create(conversation=conversation, role=Message.Role.USER, content=question)
    Message.objects.create(conversation=conversation, role=Message.Role.ASSISTANT, content=answer)
    return conversation
