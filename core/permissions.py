from __future__ import annotations

from typing import Iterable

from django.db.models import Q, QuerySet
from rest_framework import permissions

from .models import ManagerAgent, Role


def user_has_role(user, role_name: str) -> bool:
    if not user or not user.is_authenticated:
        return False
    return user.roles.filter(name=role_name).exists()


def is_agent(user) -> bool:
    return user_has_role(user, Role.Name.AGENT)


def is_manager(user) -> bool:
    return user_has_role(user, Role.Name.MANAGER)


def is_analyst(user) -> bool:
    return user_has_role(user, Role.Name.ANALYST)


def is_gd(user) -> bool:
    return user_has_role(user, Role.Name.GD)


def managed_agent_ids(manager_user) -> Iterable[int]:
    return ManagerAgent.objects.filter(manager=manager_user, is_active=True).values_list('agent_id', flat=True)


class IsGDOrAnalystOrManager(permissions.BasePermission):
    """GD/Analyst/Manager can access, Agents cannot (unless overridden)."""

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (is_gd(u) or is_analyst(u) or is_manager(u)))


class IsGDOrAnalyst(permissions.BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (is_gd(u) or is_analyst(u)))


class IsManager(permissions.BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and is_manager(u))


def filter_by_agent_scope(qs: QuerySet, user, agent_field: str = 'agent') -> QuerySet:
    """Row-level security:
    - GD/Analyst: full access
    - Manager: only their agents
    - Agent: only their own

    agent_field is model field name that points to User.
    """
    if is_gd(user) or is_analyst(user):
        return qs

    if is_manager(user):
        ids = list(managed_agent_ids(user))
        return qs.filter(**{f"{agent_field}__id__in": ids})

    # Agent
    return qs.filter(**{f"{agent_field}__id": user.id})


def filter_customers(qs: QuerySet, user) -> QuerySet:
    if is_gd(user) or is_analyst(user):
        return qs
    if is_manager(user):
        ids = list(managed_agent_ids(user))
        return qs.filter(owner_agent_id__in=ids)
    return qs.filter(owner_agent=user)


def filter_leads(qs: QuerySet, user) -> QuerySet:
    return filter_by_agent_scope(qs, user, agent_field='agent')


def filter_orders(qs: QuerySet, user) -> QuerySet:
    return filter_by_agent_scope(qs, user, agent_field='agent')


def filter_surveys(qs: QuerySet, user) -> QuerySet:
    return filter_by_agent_scope(qs, user, agent_field='agent')

class IsGDOrAnalyst(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_gd(request.user) or is_analyst(request.user)


class IsManagerOrAbove(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_gd(request.user) or is_analyst(request.user) or is_manager(request.user)


class IsAgentOrAbove(permissions.BasePermission):
    def has_permission(self, request, view):
        # any authenticated user with any role
        return bool(request.user and request.user.is_authenticated)
