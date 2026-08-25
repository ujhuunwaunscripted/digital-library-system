import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from accounts.views import student_required

from .models import Conversation
from .services import ask_librarian, save_exchange


@student_required
def chat_page(request):
    conversation = Conversation.objects.filter(student=request.user).first()
    return render(request, "chatbot/chat.html", {"conversation": conversation})


@student_required
@require_POST
def ask(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        payload = request.POST
    question = str(payload.get("question", "")).strip()
    if not question:
        return JsonResponse({"error": "Enter a question for the librarian."}, status=400)
    if len(question) > 1000:
        return JsonResponse({"error": "Please keep questions below 1,000 characters."}, status=400)
    conversation_id = payload.get("conversation_id")
    conversation = None
    if conversation_id:
        conversation = get_object_or_404(Conversation, pk=conversation_id, student=request.user)
    try:
        answer, resources = ask_librarian(question, conversation)
    except Exception:
        return JsonResponse({"error": "The librarian is temporarily unavailable. Please try again."}, status=503)
    conversation = save_exchange(request.user, question, answer, conversation)
    return JsonResponse(
        {
            "answer": answer,
            "conversation_id": conversation.pk,
            "resources": [{"id": resource.pk, "title": resource.title} for resource in resources],
        }
    )
