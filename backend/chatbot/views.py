from django.http import StreamingHttpResponse
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole

from .services import repondre, repondre_stream


class QuestionSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=500)
    precedente = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    historique = serializers.ListField(
        child=serializers.DictField(), required=False, allow_empty=True, default=list
    )


class ChatbotView(APIView):
    permission_classes = [IsStudentRole]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "chatbot"
    serializer_class = QuestionSerializer

    def post(self, request):
        data = QuestionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        return Response({"reponse": repondre(request.user, **data.validated_data)})


class ChatbotStreamView(APIView):
    permission_classes = [IsStudentRole]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "chatbot"
    serializer_class = QuestionSerializer

    def post(self, request):
        data = QuestionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        reponse = StreamingHttpResponse(
            repondre_stream(request.user, **data.validated_data),
            content_type="text/plain; charset=utf-8",
        )
        reponse["Cache-Control"] = "no-store, no-transform"
        reponse["X-Accel-Buffering"] = "no"
        return reponse
