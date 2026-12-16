import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Search, Globe, Building2, ExternalLink, MapPin, Tag, ShieldCheck, Filter } from 'lucide-react';
import { apiRequest } from '../../services/api';

interface PublicEntity {
  id: string;
  entity_name: string;
  entity_type: string;
  domain: string;
  industry: string;
  sector: string;
  stage: string;
  city: string;
  state: string;
  country: string;
  description: string;
  source_name: string;
  source_url: string;
  source_date: string;
  last_checked: string;
}

export const DiscoveryPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [countryFilter, setCountryFilter] = useState<'All' | 'India' | 'Global'>('All');
  const [selectedDomain, setSelectedDomain] = useState<string>('');

  const queryParams = new URLSearchParams();
  if (searchTerm) queryParams.set('q', searchTerm);
  if (countryFilter !== 'All') queryParams.set('country', countryFilter);
  if (selectedDomain) queryParams.set('domain', selectedDomain);
  queryParams.set('limit', '40');

  const { data: entities = [], isLoading, isError } = useQuery<PublicEntity[]>({
    queryKey: ['publicEntities', searchTerm, countryFilter, selectedDomain],
    queryFn: () => apiRequest<PublicEntity[]>(`/public/?${queryParams.toString()}`, { skipAuth: true }),
  });

  const domainPills = [
    'CleanTech',
    'IT Services',
    'Artificial Intelligence',
    'Healthcare',
    'Robotics',
    'DeepTech',
    'Food Processing',
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <Globe className="w-6 h-6 text-blue-600" />
            Public Innovation Intelligence
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Search 245,000+ DPIIT-recognized Indian startups alongside vetted global technology innovations.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-medium text-slate-500 bg-white px-3 py-2 rounded-lg border border-slate-200">
          <ShieldCheck className="w-4 h-4 text-emerald-600" />
          <span>Transparent Provenance & Citations</span>
        </div>
      </div>

      {/* Search & Country Filter Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm space-y-3">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search by innovation concept, company name, domain (e.g. Solar, Fusion), or city..."
              className="w-full pl-10 pr-4 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-white transition"
            />
          </div>

          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-1">
            {(['All', 'India', 'Global'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setCountryFilter(tab)}
                className={`px-4 py-1.5 rounded-md text-xs font-semibold transition ${countryFilter === tab
                    ? 'bg-white text-blue-600 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                  }`}
              >
                {tab === 'All' ? 'All Sources' : tab === 'India' ? '🇮🇳 DPIIT India' : '🌐 Global'}
              </button>
            ))}
          </div>
        </div>

        {/* Quick Domain Filter Pills */}
        <div className="flex items-center gap-2 flex-wrap pt-1 text-xs text-slate-500">
          <span className="flex items-center gap-1 font-semibold text-slate-600">
            <Filter className="w-3 h-3" /> Quick Filter:
          </span>
          <button
            onClick={() => setSelectedDomain('')}
            className={`px-2.5 py-1 rounded-full border transition ${!selectedDomain
                ? 'bg-blue-50 border-blue-300 text-blue-700 font-medium'
                : 'bg-white border-slate-200 hover:border-slate-300'
              }`}
          >
            All Sectors
          </button>
          {domainPills.map((dom) => (
            <button
              key={dom}
              onClick={() => setSelectedDomain(selectedDomain === dom ? '' : dom)}
              className={`px-2.5 py-1 rounded-full border transition ${selectedDomain === dom
                  ? 'bg-blue-50 border-blue-300 text-blue-700 font-medium'
                  : 'bg-white border-slate-200 hover:border-slate-300'
                }`}
            >
              {dom}
            </button>
          ))}
        </div>
      </div>

      {/* Results Section */}
      {isLoading ? (
        <div className="text-center py-16 bg-white rounded-xl border border-slate-200">
          <div className="animate-spin w-8 h-8 border-3 border-blue-600 border-t-transparent rounded-full mx-auto mb-3" />
          <p className="text-sm text-slate-600">Retrieving public innovation records...</p>
        </div>
      ) : isError ? (
        <div className="p-6 bg-red-50 text-red-700 rounded-xl border border-red-200 text-sm">
          Failed to load public entities. Ensure backend API is running at localhost:8000.
        </div>
      ) : entities.length === 0 ? (
        <div className="p-12 bg-white rounded-xl border border-slate-200 text-center space-y-3">
          <div className="p-3 bg-slate-100 rounded-full w-12 h-12 flex items-center justify-center mx-auto text-slate-400">
            <Building2 className="w-6 h-6" />
          </div>
          <h3 className="font-semibold text-slate-800">No public innovations found</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Try adjusting your search keywords or switching filters between DPIIT and Global records.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {entities.map((item) => (
            <div
              key={item.id}
              className="p-5 bg-white rounded-xl border border-slate-200 shadow-xs hover:border-blue-300 hover:shadow-sm transition flex flex-col justify-between space-y-3"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold px-2 py-0.5 bg-slate-100 text-slate-700 rounded">
                        {item.country === 'India' ? '🇮🇳 India' : `🌐 ${item.country}`}
                      </span>
                      {item.stage && (
                        <span className="text-xs font-semibold px-2 py-0.5 bg-blue-50 text-blue-700 rounded-full border border-blue-200">
                          {item.stage}
                        </span>
                      )}
                    </div>
                    <h3 className="font-bold text-slate-900 text-base leading-snug">
                      {item.entity_name}
                    </h3>
                  </div>

                  <span className="text-xs font-medium text-slate-400 shrink-0">
                    {item.entity_type}
                  </span>
                </div>

                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span className="flex items-center gap-1">
                    <Tag className="w-3.5 h-3.5 text-blue-500" />
                    {item.domain}
                  </span>
                  {(item.city || item.state) && (
                    <span className="flex items-center gap-1">
                      <MapPin className="w-3.5 h-3.5 text-slate-400" />
                      {[item.city, item.state].filter(Boolean).join(', ')}
                    </span>
                  )}
                </div>

                <p className="text-xs text-slate-600 leading-relaxed pt-1">
                  {item.description}
                </p>
              </div>

              {/* Source Provenance Footer */}
              <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                <span className="truncate max-w-[220px]" title={item.source_name}>
                  Source: <strong className="text-slate-700 font-medium">{item.source_name}</strong>
                </span>

                {item.source_url && (
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-1 text-blue-600 hover:text-blue-800 font-medium transition"
                  >
                    View Source
                    <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
