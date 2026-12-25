"""Administration des examens : rôle admin. Passage : rôle étudiant, sur ses
propres tentatives uniquement (filtrage par student=request.user)."""

from accounts.permissions import IsAdminRole, IsStudentRole  # noqa: F401
