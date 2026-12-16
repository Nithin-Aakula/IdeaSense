import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Lightbulb, PlusCircle, ShieldAlert, Clock, History, X } from 'lucide-react';
import { apiRequest } from '../../services/api';

interface IdeaItem {
  id: string;
  title: string;
  problem_statement: string;
  proposed_solution: string;
  target_users: string;
  domain: string;
  development_stage: string;
  visibility: string;
  is_draft: boolean;
  updated_at: string;
  versions?: { id: string; version_number: number }[];
}

const PREVIEW_IDEAS: IdeaItem[] = [
  {
    id: 'preview-1',
    title: 'Decentralized Cold-Chain Telemetry for Rural Clinics',
    problem_statement: 'Rural vaccine storage lacks automated outage alerts.',
    proposed_solution: 'Low-power IoT thermal nodes with mesh telemetry.',
    target_users: 'Rural health centers',
    domain: 'HealthTech & Supply Chain',
    development_stage: 'CONCEPT',
    visibility: 'PRIVATE_MATCHING',
    is_draft: false,
    updated_at: new Date().toISOString(),
    versions: [{ id: 'v1', version_number: 1 }],
  },
];

export const IdeasPage: React.FC = () => {
  const queryClient = useQueryClient();
  const hasToken = Boolean(localStorage.getItem('access_token'));
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({
    title: '',
    domain: '',
    problem_statement: '',
    proposed_solution: '',
    target_users: '',
    development_stage: 'CONCEPT',
    visibility: 'PRIVATE_MATCHING',
    is_draft: false,
  });

  const { data: liveIdeas = [], isLoading } = useQuery<IdeaItem[]>({
    queryKey: ['myIdeas'],
    queryFn: () => apiRequest<IdeaItem[]>('/ideas/'),
    enabled: hasToken,
  });

  const createMutation = useMutation({
    mutationFn: (payload: typeof form) =>
      apiRequest<IdeaItem>('/ideas/', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setShowModal(false);
      setForm({
        title: '',
        domain: '',
        problem_statement: '',
        proposed_solution: '',
        target_users: '',
        development_stage: 'CONCEPT',
        visibility: 'PRIVATE_MATCHING',
        is_draft: false,
      });
      queryClient.invalidateQueries({ queryKey: ['myIdeas'] });
    },
  });

  const ideas = hasToken ? liveIdeas : PREVIEW_IDEAS;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Private Ideas Repository</h1>
          <p className="text-sm text-slate-600">
            Your ideas are strictly private. Confidential matching never reveals raw text.
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          disabled={!hasToken}
          title={!hasToken ? 'Sign in first to record private ideas' : 'Record New Idea'}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg shadow-sm transition"
        >
          <PlusCircle className="w-4 h-4" />
          Record New Idea
        </button>
      </div>

      {!hasToken && (
        <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900">
          Showing preview idea card. Sign in via the <strong>Sign In</strong> tab to create, edit, and version your private ideas.
        </div>
      )}

      {isLoading ? (
        <div className="p-10 bg-white rounded-xl border border-slate-200 text-center text-sm text-slate-500">
          Loading private ideas...
        </div>
      ) : ideas.length === 0 ? (
        <div className="p-10 bg-white rounded-xl border border-slate-200 text-center space-y-2">
          <Lightbulb className="w-7 h-7 text-amber-500 mx-auto" />
          <h3 className="font-semibold text-slate-800">No ideas recorded yet</h3>
          <p className="text-xs text-slate-500">
            Click <strong>Record New Idea</strong> to securely document your first concept.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {ideas.map((idea) => (
            <div key={idea.id} className="p-5 bg-white rounded-xl border border-slate-200 shadow-sm hover:border-blue-300 transition space-y-3">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-2">
                  <div className="p-2 bg-amber-50 text-amber-600 rounded-lg">
                    <Lightbulb className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-900">{idea.title}</h3>
                    <span className="text-xs text-slate-500">{idea.domain}</span>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {idea.is_draft && (
                    <span className="px-2 py-0.5 text-xs font-medium bg-slate-100 text-slate-600 rounded-full">
                      Draft
                    </span>
                  )}
                  <span className="px-2 py-0.5 text-xs font-medium bg-blue-50 text-blue-700 rounded-full border border-blue-200">
                    {idea.development_stage}
                  </span>
                </div>
              </div>

              <p className="text-xs text-slate-600 line-clamp-2">{idea.problem_statement}</p>

              <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                <span className="flex items-center gap-1 text-slate-600">
                  <ShieldAlert className="w-3.5 h-3.5 text-emerald-600" />
                  {idea.visibility.replace(/_/g, ' ')}
                </span>
                <div className="flex items-center gap-3">
                  {idea.versions && (
                    <span className="flex items-center gap-1">
                      <History className="w-3.5 h-3.5" />
                      v{idea.versions.length}
                    </span>
                  )}
                  <span className="flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" />
                    {new Date(idea.updated_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showModal && (
        <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs z-50 flex items-center justify-center p-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              createMutation.mutate(form);
            }}
            className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full p-6 space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900">Record Private Idea</h3>
              <button type="button" onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
                <input
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                  placeholder="Smart Grid Controller"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Domain</label>
                <input
                  required
                  value={form.domain}
                  onChange={(e) => setForm({ ...form, domain: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                  placeholder="CleanTech, HealthTech..."
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Problem Statement</label>
              <textarea
                required
                rows={2}
                value={form.problem_statement}
                onChange={(e) => setForm({ ...form, problem_statement: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Proposed Solution</label>
              <textarea
                required
                rows={2}
                value={form.proposed_solution}
                onChange={(e) => setForm({ ...form, proposed_solution: e.target.value })}
                className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
              />
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Stage</label>
                <select
                  value={form.development_stage}
                  onChange={(e) => setForm({ ...form, development_stage: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                >
                  <option value="CONCEPT">Concept</option>
                  <option value="RESEARCH">Research</option>
                  <option value="PROTOTYPE">Prototype / MVP</option>
                  <option value="VALIDATION">Validation</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Privacy Mode</label>
                <select
                  value={form.visibility}
                  onChange={(e) => setForm({ ...form, visibility: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                >
                  <option value="PRIVATE_MATCHING">Private Matching Only</option>
                  <option value="DISCOVERABLE_SUMMARY">Discoverable Anonymised Summary</option>
                  <option value="INACTIVE">Inactive / Paused</option>
                </select>
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowModal(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-lg"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={createMutation.isPending}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-lg"
              >
                {createMutation.isPending ? 'Saving...' : 'Save Private Idea'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
