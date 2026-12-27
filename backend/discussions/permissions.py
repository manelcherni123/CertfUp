from rest_framework.permissions import BasePermission


class IsStudentOrAdminRole(BasePermission):
    message = "L'espace d'échange est réservé aux étudiants et aux administrateurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in ("student", "admin")
        )