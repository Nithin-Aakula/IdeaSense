import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  CheckCircle2,
  UserCheck,
  MessageSquare,
  Shield,
  Send,
  XCircle,
  Clock,
  Lock,
} from 'lucide-react';
import { apiRequest } from '../../services/api';

interface DisclosedFields {
  shared: boolean;
  fields: {
    display_name?: string;
    email?: string;
    broad_location?: string;
    idea_title?: string;
    problem_statement?: string;
    proposed_solution?: string;
  };
}

interface ConnectionItem {
  id: string;
  match_id: string;
  direction: 'INCOMING' | 'OUTGOING';
  status: 'PENDING' | 'ACCEPTED' | 'DECLINED' | 'IGNORED' | 'WITHDRAWN';
  intro_message: string;
  match_band: string;
  domain: string;
  anonymized_summary: string;
  other_party_disclosure: DisclosedFields;
  my_disclosure: DisclosedFields;
  created_at: string;
}

interface CollabMessage {
  id: string;
  body: string;
  is_mine: boolean;
  sender_label: string;
  created_at: string;
}

const STATUS_BADGE: Record<string, string> = {
  PENDING: 'bg-amber-100 text-amber-800 border-amber-200',
  ACCEPTED: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  DECLINED: 'bg-rose-100 text-rose-800 border-rose-200',
  IGNORED: 'bg-slate-100 text-slate-600 border-slate-200',
  WITHDRAWN: 'bg-slate-100 text-slate-500 border-slate-200',
};

const CollaborationRoom: React.FC<{ connectionId: string }> = ({ connectionId }) => {
  const queryClient = useQueryClient();
  const [messageText, setMessageText] = useState('');

  const { data: messages = [] } = useQuery<CollabMessage[]>({
    queryKey: ['connectionMessages', connectionId],
    queryFn: () => apiRequest<CollabMessage[]>(`/connections/${connectionId}/messages/`),
  });

  const sendMutation = useMutation({
    mutationFn: (body: string) =>
      apiRequest(`/connections/${connectionId}/messages/`, {
        method: 'POST',
        body: JSON.stringify({ body }),
      }),
    onSuccess: () => {
      setMessageText('');
      queryClient.invalidateQueries({ queryKey: ['connectionMessages', connectionId] });
    },
  });

  return (
    <div className="mt-4 pt-4 border-t border-slate-200 space-y-3">
      <div className="flex items-center gap-2 text-xs font-semibold text-slate-700">
        <MessageSquare className="w-4 h-4 text-blue-600" />
        Private Collaboration Space
      </div>

      <div className="max-h-48 overflow-y-auto space-y-2 bg-slate-50 p-3 rounded-lg border border-slate-200">
        {messages.length === 0 ? (
          <p className="text-xs text-slate-400 text-center py-2">
            Mutual consent established. Start your conversation below.
          </p>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`p-2.5 rounded-lg text-xs max-w-[85%] ${
                msg.is_mine
                  ? 'bg-blue-600 text-white ml-auto'
                  : 'bg-white border border-slate-200 text-slate-800'
              }`}
            >
              <div className={`font-semibold mb-0.5 ${msg.is_mine ? 'text-blue-100' : 'text-slate-500'}`}>
                {msg.sender_label}
              </div>
              <div>{msg.body}</div>
            </div>
          ))
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (messageText.trim()) sendMutation.mutate(messageText.trim());
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={messageText}
          onChange={(e) => setMessageText(e.target.value)}
          placeholder="Write a message within agreed sharing boundaries..."
          className="flex-1 px-3 py-2 border border-slate-200 rounded-lg text-xs focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={sendMutation.isPending || !messageText.trim()}
          className="px-3.5 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1"
        >
          <Send className="w-3.5 h-3.5" />
          Send
        </button>
      </form>
    </div>
  );
};

export const ConnectionsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const hasToken = Boolean(localStorage.getItem('access_token'));
  const [acceptingId, setAcceptingId] = useState<string | null>(null);
  const [acceptScope, setAcceptScope] = useState({
    share_display_name: true,
    share_broad_location: true,
    share_email: false,
    share_idea_title: false,
    share_problem_statement: true,
    share_proposed_solution: false,
  });

  const { data: connections = [], isLoading } = useQuery<ConnectionItem[]>({
    queryKey: ['connections'],
    queryFn: () => apiRequest<ConnectionItem[]>('/connections/'),
    enabled: hasToken,
  });

  const respondMutation = useMutation({
    mutationFn: (payload: {
      connectionId: string;
      action: 'ACCEPT' | 'DECLINE' | 'IGNORE' | 'WITHDRAW';
      consent_scope?: typeof acceptScope;
    }) =>
      apiRequest(`/connections/${payload.connectionId}/respond/`, {
        method: 'POST',
        body: JSON.stringify({
          action: payload.action,
          consent_scope: payload.consent_scope,
        }),
      }),
    onSuccess: () => {
      setAcceptingId(null);
      queryClient.invalidateQueries({ queryKey: ['connections'] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Consent & Connections</h1>
        <p className="text-sm text-slate-600">
          Manage two-way handshake requests. Information is only revealed after mutual consent.
        </p>
      </div>

      {!hasToken ? (
        <div className="p-6 bg-white rounded-xl border border-slate-200 text-center space-y-3">
          <div className="inline-flex p-3 bg-emerald-50 rounded-full text-emerald-600">
            <UserCheck className="w-6 h-6" />
          </div>
          <h3 className="font-semibold text-slate-800">Sign In to Manage Connections</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            When an innovator requests to connect on a potential match, you will see a neutral request note here. You decide what to share.
          </p>
          <div className="pt-4 flex items-center justify-center gap-6 text-xs text-slate-500">
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" /> Granular Field Sharing
            </span>
            <span className="flex items-center gap-1.5">
              <MessageSquare className="w-4 h-4 text-blue-500" /> Private Collaboration Room
            </span>
          </div>
        </div>
      ) : isLoading ? (
        <div className="p-8 bg-white rounded-xl border border-slate-200 text-center text-sm text-slate-500">
          Loading connection requests...
        </div>
      ) : connections.length === 0 ? (
        <div className="p-8 bg-white rounded-xl border border-slate-200 text-center space-y-3">
          <div className="inline-flex p-3 bg-emerald-50 rounded-full text-emerald-600">
            <UserCheck className="w-6 h-6" />
          </div>
          <h3 className="font-semibold text-slate-800">No Pending Requests</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            Run a semantic match on your ideas and request a mutual connection to start collaborating safely.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {connections.map((conn) => (
            <div key={conn.id} className="p-5 bg-white rounded-xl border border-slate-200 shadow-xs space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className={`px-2.5 py-0.5 text-xs font-semibold rounded-full border ${STATUS_BADGE[conn.status]}`}>
                    {conn.status}
                  </span>
                  <span className="text-xs font-medium px-2 py-0.5 bg-slate-100 text-slate-700 rounded">
                    {conn.direction === 'INCOMING' ? '📥 Incoming Request' : '📤 Sent Request'}
                  </span>
                  <span className="text-xs text-slate-500">
                    Domain: <strong>{conn.domain}</strong> ({conn.match_band} Similarity)
                  </span>
                </div>
                <span className="flex items-center gap-1 text-xs text-slate-400">
                  <Clock className="w-3.5 h-3.5" />
                  {new Date(conn.created_at).toLocaleDateString()}
                </span>
              </div>

              <div className="p-3.5 bg-slate-50 rounded-lg border border-slate-100 text-xs text-slate-700 space-y-1.5">
                <div className="font-semibold text-slate-800">Anonymized Concept Summary</div>
                <p>{conn.anonymized_summary}</p>
                {conn.intro_message && (
                  <div className="pt-2 border-t border-slate-200/70">
                    <span className="font-semibold text-slate-700">Introductory Note: </span>
                    <span className="italic">"{conn.intro_message}"</span>
                  </div>
                )}
              </div>

              {/* Action Controls for PENDING */}
              {conn.status === 'PENDING' && conn.direction === 'INCOMING' && (
                <div className="space-y-3">
                  {acceptingId === conn.id ? (
                    <div className="p-4 bg-blue-50/50 border border-blue-200 rounded-xl space-y-3">
                      <div className="flex items-center gap-2 text-xs font-semibold text-blue-900">
                        <Shield className="w-4 h-4 text-blue-600" />
                        Select what you consent to share upon acceptance:
                      </div>
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs text-slate-700">
                        {[
                          { key: 'share_display_name', label: 'Display Name' },
                          { key: 'share_broad_location', label: 'Broad Location' },
                          { key: 'share_email', label: 'Email Address' },
                          { key: 'share_idea_title', label: 'Idea Title' },
                          { key: 'share_problem_statement', label: 'Problem Statement' },
                          { key: 'share_proposed_solution', label: 'Proposed Solution' },
                        ].map((opt) => (
                          <label key={opt.key} className="flex items-center gap-2 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={acceptScope[opt.key as keyof typeof acceptScope]}
                              onChange={(e) =>
                                setAcceptScope((prev) => ({ ...prev, [opt.key]: e.target.checked }))
                              }
                              className="rounded border-slate-300 text-blue-600"
                            />
                            {opt.label}
                          </label>
                        ))}
                      </div>
                      <div className="flex gap-2 pt-1">
                        <button
                          onClick={() =>
                            respondMutation.mutate({
                              connectionId: conn.id,
                              action: 'ACCEPT',
                              consent_scope: acceptScope,
                            })
                          }
                          className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold"
                        >
                          Confirm Mutual Consent
                        </button>
                        <button
                          onClick={() => setAcceptingId(null)}
                          className="px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-100 rounded-lg"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setAcceptingId(conn.id)}
                        className="flex items-center gap-1.5 px-3.5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-semibold"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Accept & Set Sharing Scope
                      </button>
                      <button
                        onClick={() => respondMutation.mutate({ connectionId: conn.id, action: 'DECLINE' })}
                        className="flex items-center gap-1.5 px-3.5 py-2 bg-white border border-slate-200 hover:bg-rose-50 hover:text-rose-700 text-slate-700 rounded-lg text-xs font-semibold"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                        Decline
                      </button>
                      <button
                        onClick={() => respondMutation.mutate({ connectionId: conn.id, action: 'IGNORE' })}
                        className="px-3 py-2 text-xs text-slate-500 hover:text-slate-700"
                      >
                        Ignore
                      </button>
                    </div>
                  )}
                </div>
              )}

              {conn.status === 'PENDING' && conn.direction === 'OUTGOING' && (
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span className="flex items-center gap-1.5">
                    <Lock className="w-3.5 h-3.5" />
                    Awaiting recipient decision. Private profiles remain concealed.
                  </span>
                  <button
                    onClick={() => respondMutation.mutate({ connectionId: conn.id, action: 'WITHDRAW' })}
                    className="text-rose-600 hover:underline font-medium"
                  >
                    Withdraw Request
                  </button>
                </div>
              )}

              {/* Mutual Disclosure & Collaboration Space */}
              {conn.status === 'ACCEPTED' && (
                <div>
                  <div className="p-4 bg-emerald-50/50 border border-emerald-200 rounded-xl space-y-2 text-xs">
                    <div className="font-semibold text-emerald-900 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      Mutually Consented Details Shared by Counterpart
                    </div>
                    {conn.other_party_disclosure.shared ? (
                      <div className="grid sm:grid-cols-2 gap-2 text-slate-700 pt-1">
                        {Object.entries(conn.other_party_disclosure.fields).map(([k, v]) => (
                          <div key={k} className="bg-white p-2 rounded border border-emerald-100">
                            <span className="font-semibold capitalize text-slate-500">
                              {k.replace(/_/g, ' ')}:
                            </span>{' '}
                            <span>{String(v)}</span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-slate-600">Counterpart has not enabled field sharing yet.</p>
                    )}
                  </div>

                  <CollaborationRoom connectionId={conn.id} />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
