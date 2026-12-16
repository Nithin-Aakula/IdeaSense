from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.matching.models import MatchRecord
from apps.consent.models import ConsentRecord
from apps.audit.models import AuditEvent, UserBlock
from services.disclosure.policy import redact_identifying_tokens
from .models import ConnectionRequest, CollaborationMessage
from .serializers import (
    ConnectionRequestSerializer,
    ConsentScopeSerializer,
    CollaborationMessageSerializer,
)


class CreateConnectionRequestView(APIView):
    """Initiates a consent-based connection request for a PRIVATE_IDEA match."""
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'connection_request'

    def post(self, request, match_id):
        match = get_object_or_404(MatchRecord, id=match_id, query_idea__owner=request.user)
        if match.candidate_type != 'PRIVATE_IDEA' or match.candidate_idea is None:
            return Response(
                {'detail': 'Connection requests are only applicable to private community matches.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        recipient = match.candidate_idea.owner
        if recipient.id == request.user.id:
            return Response(
                {'detail': 'Cannot send a connection request to yourself.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        is_blocked = UserBlock.objects.filter(
            Q(blocker=recipient, blocked_user=request.user) |
            Q(blocker=request.user, blocked_user=recipient)
        ).exists()
        if is_blocked:
            return Response(
                {'detail': 'Connection request cannot be sent due to an active block.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        existing = ConnectionRequest.objects.filter(
            match=match, requester=request.user, status='PENDING'
        ).first()
        if existing:
            return Response(
                {'detail': 'A pending connection request already exists for this match.'},
                status=status.HTTP_409_CONFLICT,
            )

        raw_intro = str(request.data.get('intro_message', '')).strip()[:1000]
        safe_intro = redact_identifying_tokens(raw_intro, idea=match.query_idea)

        conn = ConnectionRequest.objects.create(
            match=match,
            requester=request.user,
            recipient=recipient,
            status='PENDING',
            intro_message=safe_intro,
        )

        # Save requester's pre-approved sharing scope if accepted
        scope_data = request.data.get('consent_scope', {})
        scope_ser = ConsentScopeSerializer(data=scope_data)
        scope_ser.is_valid(raise_exception=True)
        ConsentRecord.objects.update_or_create(
            connection=conn,
            user=request.user,
            defaults={**scope_ser.validated_data, 'decision': 'GRANTED'},
        )

        AuditEvent.objects.create(
            actor=request.user,
            action='CONNECTION_REQUEST_SENT',
            resource_type='CONNECTION',
            resource_id=str(conn.id),
            metadata={'match_id': str(match.id)},
        )

        serializer = ConnectionRequestSerializer(conn, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ConnectionListView(generics.ListAPIView):
    """Lists incoming and outgoing connection requests for the authenticated user."""
    serializer_class = ConnectionRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return (
            ConnectionRequest.objects
            .filter(Q(requester=user) | Q(recipient=user))
            .select_related('match', 'match__query_idea', 'match__candidate_idea', 'requester', 'recipient')
            .prefetch_related('consents')
        )


class RespondConnectionView(APIView):
    """Handles recipient ACCEPT/DECLINE/IGNORE or requester WITHDRAW."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, connection_id):
        conn = get_object_or_404(ConnectionRequest, id=connection_id)
        if request.user.id not in (conn.requester_id, conn.recipient_id):
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)

        action = str(request.data.get('action', '')).upper()

        if request.user.id == conn.requester_id:
            if action != 'WITHDRAW':
                return Response(
                    {'detail': 'Requester can only WITHDRAW a connection request.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            conn.status = 'WITHDRAWN'
            conn.save(update_fields=['status', 'updated_at'])
            ConsentRecord.objects.filter(connection=conn, user=request.user).update(decision='REVOKED')
            AuditEvent.objects.create(
                actor=request.user,
                action='CONNECTION_WITHDRAWN',
                resource_type='CONNECTION',
                resource_id=str(conn.id),
            )
            return Response(ConnectionRequestSerializer(conn, context={'request': request}).data)

        # Recipient actions
        if conn.status != 'PENDING':
            return Response(
                {'detail': f'Cannot respond to a connection with status {conn.status}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if action not in ('ACCEPT', 'DECLINE', 'IGNORE'):
            return Response(
                {'detail': 'Action must be ACCEPT, DECLINE, or IGNORE.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        status_map = {'ACCEPT': 'ACCEPTED', 'DECLINE': 'DECLINED', 'IGNORE': 'IGNORED'}
        conn.status = status_map[action]
        conn.save(update_fields=['status', 'updated_at'])

        if action == 'ACCEPT':
            scope_data = request.data.get('consent_scope', {})
            scope_ser = ConsentScopeSerializer(data=scope_data)
            scope_ser.is_valid(raise_exception=True)
            ConsentRecord.objects.update_or_create(
                connection=conn,
                user=request.user,
                defaults={**scope_ser.validated_data, 'decision': 'GRANTED'},
            )
        else:
            ConsentRecord.objects.update_or_create(
                connection=conn,
                user=request.user,
                defaults={'decision': 'DECLINED'},
            )

        AuditEvent.objects.create(
            actor=request.user,
            action=f'CONNECTION_{conn.status}',
            resource_type='CONNECTION',
            resource_id=str(conn.id),
        )

        return Response(ConnectionRequestSerializer(conn, context={'request': request}).data)


class UpdateConsentView(APIView):
    """Allows either party in an accepted connection to update or revoke their shared fields."""
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, connection_id):
        conn = get_object_or_404(ConnectionRequest, id=connection_id)
        if request.user.id not in (conn.requester_id, conn.recipient_id):
            return Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)

        decision = str(request.data.get('decision', 'GRANTED')).upper()
        if decision not in ('GRANTED', 'REVOKED'):
            return Response({'detail': 'Decision must be GRANTED or REVOKED.'}, status=status.HTTP_400_BAD_REQUEST)

        scope_ser = ConsentScopeSerializer(data=request.data, partial=True)
        scope_ser.is_valid(raise_exception=True)
        ConsentRecord.objects.update_or_create(
            connection=conn,
            user=request.user,
            defaults={**scope_ser.validated_data, 'decision': decision},
        )

        AuditEvent.objects.create(
            actor=request.user,
            action='CONSENT_UPDATED',
            resource_type='CONNECTION',
            resource_id=str(conn.id),
            metadata={'decision': decision},
        )

        return Response(ConnectionRequestSerializer(conn, context={'request': request}).data)


class CollaborationMessagesView(APIView):
    """Controlled communication room unlocked ONLY when connection status is ACCEPTED."""
    permission_classes = [permissions.IsAuthenticated]

    def _get_accepted_connection(self, request, connection_id):
        conn = get_object_or_404(ConnectionRequest, id=connection_id)
        if request.user.id not in (conn.requester_id, conn.recipient_id):
            return None, Response({'detail': 'Not authorized.'}, status=status.HTTP_403_FORBIDDEN)
        if conn.status != 'ACCEPTED':
            return None, Response(
                {'detail': 'Collaboration space is only unlocked after mutual acceptance.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return conn, None

    def get(self, request, connection_id):
        conn, err = self._get_accepted_connection(request, connection_id)
        if err:
            return err
        msgs = conn.messages.select_related('sender', 'sender__profile').all()
        return Response(CollaborationMessageSerializer(msgs, many=True, context={'request': request}).data)

    def post(self, request, connection_id):
        conn, err = self._get_accepted_connection(request, connection_id)
        if err:
            return err
        body = str(request.data.get('body', '')).strip()[:2000]
        if not body:
            return Response({'detail': 'Message body cannot be empty.'}, status=status.HTTP_400_BAD_REQUEST)
        msg = CollaborationMessage.objects.create(connection=conn, sender=request.user, body=body)
        return Response(
            CollaborationMessageSerializer(msg, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )
