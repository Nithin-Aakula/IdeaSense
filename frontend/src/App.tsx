import React from 'react';
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Lightbulb, Shield, Search, Sparkles, UserCheck, LogIn } from 'lucide-react';
import { IdeasPage } from './features/ideas/IdeasPage';
import { MatchesPage } from './features/matches/MatchesPage';
import { DiscoveryPage } from './features/discovery/DiscoveryPage';
import { ConnectionsPage } from './features/connections/ConnectionsPage';
import { AuthPage } from './features/auth/AuthPage';

const queryClient = new QueryClient();

const Navigation: React.FC = () => {
  const location = useLocation();

  const navLinks = [
    { to: '/', label: 'My Ideas', icon: Lightbulb },
    { to: '/matches', label: 'Matches', icon: Sparkles },
    { to: '/discovery', label: 'Public Discovery', icon: Search },
    { to: '/connections', label: 'Consent & Connections', icon: UserCheck },
    { to: '/auth', label: 'Sign In', icon: LogIn },
  ];

  return (
    <nav className="bg-white border-b border-slate-200 sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4 flex items-center justify-between h-16">
        <Link to="/" className="flex items-center gap-2.5 font-bold text-slate-900 tracking-tight">
          <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center text-white shadow-sm">
            <Shield className="w-4 h-4" />
          </div>
          <span>Idea Sense</span>
          <span className="text-xs px-2 py-0.5 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full font-medium">Pilot Ready</span>
        </Link>

        <div className="flex items-center gap-1">
          {navLinks.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                  active
                    ? 'bg-blue-50 text-blue-600'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
        </div>
      </div>
    </nav>
  );
};

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="min-h-screen bg-slate-50 flex flex-col">
          <Navigation />
          <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
            <Routes>
              <Route path="/" element={<IdeasPage />} />
              <Route path="/matches" element={<MatchesPage />} />
              <Route path="/discovery" element={<DiscoveryPage />} />
              <Route path="/connections" element={<ConnectionsPage />} />
              <Route path="/auth" element={<AuthPage />} />
            </Routes>
          </main>
          <footer className="border-t border-slate-200 bg-white py-4 px-4 text-center text-xs text-slate-500 space-y-1">
            <div className="font-medium text-slate-600">
              Idea Sense — Where ideas find their counterparts. Privacy-first innovation discovery.
            </div>
            <div>
              Disclaimer: Match indicators are AI-assisted leads for human review and do not constitute legal, patentability, or ownership determinations.
            </div>
          </footer>
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
