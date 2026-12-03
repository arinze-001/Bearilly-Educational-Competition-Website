
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from apps.accounts.api.serializers import (
    StudentRegistrationSerializer,
    UserProfileSerializer,
)


class StudentRegistrationView(generics.CreateAPIView):
    serializer_class = StudentRegistrationSerializer
    permission_classes = [AllowAny]


class UserProfileView(generics.RetrieveAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user
