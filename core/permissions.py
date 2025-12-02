"""
Custom permissions for role-based access control.
"""
from rest_framework import permissions


class IsTeacher(permissions.BasePermission):
    """
    Permission to only allow teachers to access.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_teacher


class IsStudent(permissions.BasePermission):
    """
    Permission to only allow students to access.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and not request.user.is_teacher


class IsTeacherOrReadOnly(permissions.BasePermission):
    """
    Permission to allow teachers to edit, others to read.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_authenticated and request.user.is_teacher


class IsOwnerOrTeacher(permissions.BasePermission):
    """
    Permission to allow owners or teachers to access.
    """
    def has_object_permission(self, request, view, obj):
        # Teachers can access everything
        if request.user.is_teacher:
            return True
        # Students can only access their own objects
        if hasattr(obj, 'student'):
            return obj.student == request.user
        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        return False
