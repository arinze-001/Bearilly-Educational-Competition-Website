
from django.shortcuts import get_object_or_404

from rest_framework import generics

from apps.students.models import StudentProfile, GuardianProfile
from apps.students.api.serializers import (
    StudentProfileSerializer,
    GuardianProfileSerializer,
)
from apps.students.api.permissions import IsStudentRole


class StudentProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = StudentProfileSerializer
    permission_classes = [IsStudentRole]

    def get_object(self):
        return get_object_or_404(
            StudentProfile,
            user=self.request.user,
        )


class StudentProfileCreateView(generics.CreateAPIView):
    serializer_class = StudentProfileSerializer
    permission_classes = [IsStudentRole]


class GuardianListCreateView(generics.ListCreateAPIView):
    serializer_class = GuardianProfileSerializer
    permission_classes = [IsStudentRole]

    def get_queryset(self):
        return GuardianProfile.objects.filter(
            student__user=self.request.user
        ).order_by("-created_at")


class GuardianDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = GuardianProfileSerializer
    permission_classes = [IsStudentRole]

    def get_queryset(self):
        return GuardianProfile.objects.filter(
            student__user=self.request.user
        )
