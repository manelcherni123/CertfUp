from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    message = "Vous devez être administrateur pour effectuer cette action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "admin"
        )


class IsStudentRole(BasePermission):
    message = "Cette action est réservée aux étudiants."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "student"
        )
