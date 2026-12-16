import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { EyeOff, UserPlus, Sparkles, Globe, RefreshCw, ShieldCheck, ExternalLink, AlertCircle, X, Check, Flag } from 'lucide-react';
import { apiRequest } from '../../services/api';

interface IdeaSummary {
  id: string;
  title: string;
  domain: string;
}

interface MatchItem {
  id: string;
  candidate_type: 'PUBLIC_ENTITY' | 'PRIVATE_IDEA';
  band: 'HIGH' | 'MODERATE' | 'LOW';
  problem_overlap_score: number;
  solution_overlap_score: number;
  explanation: string;
  domain: string;
  stage: string;
  public_entity: {
    id: string;
    entity_name: string;
    entity_type: string;
    country: string;
    city: string;
    state: string;
    description: string;
    source_name: string;
    source_url: string;
  } | null;
  anonymized_summary: string | null;
}

const BAND_STYLES: Record<string, string> = {
  HIGH: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  MODERATE: 'bg-amber-100 text-amber-800 border-amber-200',
  LOW: 'bg-slate-100 text-slate-700 border-slate-200',
};

const BAND_LABELS: Record<string, string> = {
  HIGH: 'High Potential Similarity',
  MODERATE: 'Moderate Potential Similarity',
  LOW: 'Low Potential Similarity',
};

export const MatchesPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedIdeaId, setSelectedIdeaId] = useState<string>('');
  const [requestMatch, setRequestMatch] = useState<MatchItem | null>(null);
  const [introMessage, setIntroMessage] = useState('');
  const [consentScope, setConsentScope] = useState({
    share_display_name: true,
    share_broad_location: true,
    share_email: false,
    share_idea_title: false,
    share_problem_statement: false,
    share_proposed_solution: false,
  });
  const [sentSuccess, setSentSuccess] = useState<string | null>(null);
  const [reportedIds, setReportedIds] = useState<Record<string, boolean>>({});

  const hasToken = Boolean(localStorage.getItem('access_token'));

  const { data: ideas = [] } = useQuery<IdeaSummary[]>({
    queryKey: ['myIdeas'],
    queryFn: () => apiRequest<IdeaSummary[]>('/ideas/'),
    enabled: hasToken,
  });

  const activeIdeaId = selectedIdeaId || ideas[0]?.id || '';

  const { data: matches = [], isLoading: matchesLoading } = useQuery<MatchItem[]>({
    queryKey: ['ideaMatches', activeIdeaId],
    queryFn: () => apiRequest<MatchItem[]>(`/matching/ideas/${activeIdeaId}/matches/`),
    enabled: hasToken && Boolean(activeIdeaId),
  });

  const searchMutation = useMutation({
    mutationFn: (ideaId: string) =>
      apiRequest<{ matches: MatchItem[] }>(`/matching/ideas/${ideaId}/search/`, {
        method: 'POST',
        body: JSON.stringify({ top_k: 15, include_public: true, include_private: true }),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ideaMatches', activeIdeaId] });
    },
  });

  const connectMutation = useMutation({
    mutationFn: (payload: { matchId: string; intro_message: string; consent_scope: typeof consentScope }) =>
      apiRequest(`/connections/matches/${payload.matchId}/request/`, {
        method: 'POST',
        body: JSON.stringify({
          intro_message: payload.intro_message,
          consent_scope: payload.consent_scope,
        }),
      }),
    onSuccess: () => {
      setSentSuccess(requestMatch?.id || null);
      setRequestMatch(null);
      setIntroMessage('');
      queryClient.invalidateQueries({ queryKey: ['connections'] });
    },
  });

  const reportMutation = useMutation({
    mutationFn: (matchId: string) =>
      apiRequest('/audit/reports/', {
        method: 'POST',
        body: JSON.stringify({
          target_type: 'MATCH',
          target_id: matchId,
          reason: 'INACCURATE_MATCH',
          details: 'Flagged by user for trust & safety review.',
        }),
      }),
    onSuccess: (_data, matchId) => {
      setReportedIds((prev) => ({ ...prev, [matchId]: true }));
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Confidential Matches</h1>
          <p className="text-sm text-slate-600">
            Semantic & lexical discovery across public innovations and eligible private community ideas.
          </p>
        </div>

        {hasToken && ideas.length > 0 && (
          <div className="flex items-center gap-2">
            <select
              value={activeIdeaId}
              onChange={(e) => setSelectedIdeaId(e.target.value)}
              className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {ideas.map((idea) => (
                <option key={idea.id} value={idea.id}>
                  {idea.title} ({idea.domain})
                </option>
              ))}
            </select>

            <button
              onClick={() => activeIdeaId && searchMutation.mutate(activeIdeaId)}
              disabled={searchMutation.isPending}
              className="flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold transition shadow-xs"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${searchMutation.isPending ? 'animate-spin' : ''}`} />
              {searchMutation.isPending ? 'Matching...' : 'Run Semantic Match'}
            </button>
          </div>
        )}
      </div>

      {/* Disclaimer */}
      <div className="p-3.5 bg-blue-50/70 border border-blue-200/80 rounded-xl flex items-start gap-2.5 text-xs text-blue-900">
        <ShieldCheck className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
        <span>
          Similarity bands are AI-assisted indicators for human review, not legal or patentability determinations. Private community matches never expose author identities or raw idea text without mutual consent.
        </span>
      </div>

      {!hasToken ? (
        <div className="p-5 bg-white rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="px-2.5 py-1 text-xs font-semibold bg-amber-100 text-amber-800 rounded-full border border-amber-200">
                Moderate Potential Similarity (Preview)
              </span>
              <span className="text-xs text-slate-500">Domain: Smart Mobility & IoT</span>
            </div>
            <span className="text-xs text-slate-400">Sign in to run live matching</span>
          </div>

          <div className="p-4 bg-slate-50 rounded-lg border border-slate-100 space-y-2">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-700 uppercase tracking-wide">
              <Sparkles className="w-3.5 h-3.5 text-amber-500" />
              Policy-Approved Anonymized Summary
            </div>
            <p className="text-sm text-slate-700 leading-relaxed">
              A fellow innovator is exploring sensor-driven automatic impact detection and telemetric emergency notification for riders, focusing on latency-sensitive alerting.
            </p>
          </div>

          <div className="pt-2 flex items-center justify-between">
            <span className="flex items-center gap-1.5 text-xs text-slate-500">
              <EyeOff className="w-3.5 h-3.5 text-slate-400" />
              Owner name & proprietary details concealed
            </span>
            <span className="text-xs text-slate-400 italic">Sign in to request connections</span>
          </div>
        </div>
      ) : matchesLoading ? (
        <div className="text-center py-12 bg-white rounded-xl border border-slate-200 text-sm text-slate-500">
          Loading match records...
        </div>
      ) : matches.length === 0 ? (
        <div className="p-10 bg-white rounded-xl border border-slate-200 text-center space-y-2">
          <AlertCircle className="w-7 h-7 text-slate-400 mx-auto" />
          <h3 className="font-semibold text-slate-800">No matches generated yet</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            Click <strong>Run Semantic Match</strong> above to compare your selected idea against DPIIT startups, global innovations, and eligible community ideas.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {matches.map((match) => (
            <div key={match.id} className="p-5 bg-white rounded-xl border border-slate-200 shadow-xs space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className={`px-2.5 py-1 text-xs font-semibold rounded-full border ${BAND_STYLES[match.band] || BAND_STYLES.LOW}`}>
                    {BAND_LABELS[match.band] || match.band}
                  </span>
                  <span className="text-xs font-medium px-2 py-0.5 bg-slate-100 text-slate-700 rounded">
                    {match.candidate_type === 'PUBLIC_ENTITY' ? '🌐 Public Innovation' : '🔒 Community Idea'}
                  </span>
                  <span className="text-xs text-slate-500">Domain: {match.domain}</span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span>Problem Fit: <strong>{Math.round(match.problem_overlap_score * 100)}%</strong></span>
                  <span>Solution Fit: <strong>{Math.round(match.solution_overlap_score * 100)}%</strong></span>
                </div>
              </div>

              {match.candidate_type === 'PUBLIC_ENTITY' && match.public_entity ? (
                <div className="p-4 bg-slate-50 rounded-lg border border-slate-100 space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 font-semibold text-slate-900 text-sm">
                      <Globe className="w-4 h-4 text-blue-600" />
                      {match.public_entity.entity_name}
                      <span className="text-xs font-normal text-slate-500">
                        ({[match.public_entity.city, match.public_entity.country].filter(Boolean).join(', ')})
                      </span>
                    </div>
                    {match.public_entity.source_url && (
                      <a
                        href={match.public_entity.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 text-xs text-blue-600 hover:underline font-medium"
                      >
                        {match.public_entity.source_name}
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                  <p className="text-xs text-slate-700 leading-relaxed">{match.public_entity.description}</p>
                  <p className="text-xs text-slate-500 italic">{match.explanation}</p>
                </div>
              ) : (
                <div className="space-y-3">
                  <div className="p-4 bg-slate-50 rounded-lg border border-slate-100 space-y-2">
                    <div className="flex items-center gap-2 text-xs font-semibold text-slate-700 uppercase tracking-wide">
                      <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                      Policy-Approved Anonymized Summary
                    </div>
                    <p className="text-sm text-slate-700 leading-relaxed">
                      {match.anonymized_summary}
                    </p>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-xs text-slate-500">
                      <EyeOff className="w-3.5 h-3.5 text-slate-400" />
                      Owner name & proprietary details concealed
                    </span>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => reportMutation.mutate(match.id)}
                        disabled={reportedIds[match.id]}
                        className="flex items-center gap-1 px-2.5 py-1.5 text-xs text-slate-500 hover:text-rose-600 disabled:text-emerald-600 transition"
                        title="Report inaccurate or potentially identifying match"
                      >
                        <Flag className="w-3.5 h-3.5" />
                        {reportedIds[match.id] ? 'Reported' : 'Report'}
                      </button>
                      {sentSuccess === match.id ? (
                        <span className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700 bg-emerald-50 px-3 py-1.5 rounded-lg border border-emerald-200">
                          <Check className="w-3.5 h-3.5" />
                          Connection Request Sent
                        </span>
                      ) : (
                        <button
                          onClick={() => setRequestMatch(match)}
                          className="flex items-center gap-1.5 px-3.5 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-medium transition"
                        >
                          <UserPlus className="w-3.5 h-3.5" />
                          Request Mutual Connection
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Connection Request & Consent Scope Modal */}
      {requestMatch && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full p-6 space-y-5">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Request Mutual Connection</h3>
              <button onClick={() => setRequestMatch(null)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <p className="text-xs text-slate-600">
              Send a neutral connection request. Your private idea details remain protected unless you explicitly check them below AND the other innovator accepts.
            </p>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Introductory Note (identifiers automatically redacted)
              </label>
              <textarea
                rows={3}
                value={introMessage}
                onChange={(e) => setIntroMessage(e.target.value)}
                placeholder="Hi, I'm exploring a related problem space and would like to connect to discuss potential collaboration."
                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div className="space-y-2 bg-slate-50 p-3.5 rounded-xl border border-slate-200">
              <div className="text-xs font-semibold text-slate-700">
                What I consent to share if accepted:
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs text-slate-600">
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
                      checked={consentScope[opt.key as keyof typeof consentScope]}
                      onChange={(e) =>
                        setConsentScope((prev) => ({ ...prev, [opt.key]: e.target.checked }))
                      }
                      className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                    />
                    {opt.label}
                  </label>
                ))}
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                onClick={() => setRequestMatch(null)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
              >
                Cancel
              </button>
              <button
                onClick={() =>
                  connectMutation.mutate({
                    matchId: requestMatch.id,
                    intro_message: introMessage,
                    consent_scope: consentScope,
                  })
                }
                disabled={connectMutation.isPending}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold rounded-lg"
              >
                {connectMutation.isPending ? 'Sending...' : 'Send Connection Request'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
