import React, { useState } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  ShieldCheck, 
  AlertTriangle, 
  Activity, 
  FileText, 
  ChevronRight, 
  RefreshCw,
  Search,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Image as ImageIcon
} from 'lucide-react';

interface Violation {
  id: string;
  severity: 'Critical' | 'Major' | 'Minor';
  description: string;
  evidence: string[];
  impact: string;
}

interface ComplianceReport {
  overall_status: string;
  summary: string;
  violations: Violation[];
  root_cause_analysis: string;
  recommendations: string[];
}

const App: React.FC = () => {
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<ComplianceReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'logs' | 'graph'>('logs');
  const [selectedImage, setSelectedImage] = useState<string>('compliant_temperature_profile.png');

  const analyze = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.get('http://localhost:8000/api/analyze');
      setReport(response.data.report);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to connect to the analysis engine. Ensure the backend is running and SEED_API_KEY is set.');
    } finally {
      setLoading(false);
    }
  };

  const analyzeGraph = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await axios.post('http://localhost:8000/api/analyze-graph', { image_filename: selectedImage });
      setReport(response.data.report);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to connect to the analysis engine.');
    } finally {
      setLoading(false);
    }
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'Critical': return 'text-red-400 bg-red-400/10 border-red-400/20';
      case 'Major': return 'text-orange-400 bg-orange-400/10 border-orange-400/20';
      case 'Minor': return 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20';
      default: return 'text-blue-400 bg-blue-400/10 border-blue-400/20';
    }
  };

  const getStatusIcon = (status: string) => {
    if (status.includes('Critical')) return <XCircle className="w-8 h-8 text-red-500" />;
    if (status.includes('Non-Compliant')) return <AlertCircle className="w-8 h-8 text-orange-500" />;
    return <CheckCircle2 className="w-8 h-8 text-emerald-500" />;
  };

  return (
    <div className="min-h-screen bg-background text-slate-200 p-6 md:p-12 font-sans selection:bg-accent/30">
      {/* Background Glow */}
      <div className="fixed top-0 left-0 w-full h-full overflow-hidden pointer-events-none -z-10">
        <div className="absolute -top-[10%] -left-[10%] w-[40%] h-[40%] bg-accent/10 blur-[120px] rounded-full" />
        <div className="absolute top-[40%] -right-[10%] w-[30%] h-[30%] bg-emerald-500/5 blur-[120px] rounded-full" />
      </div>

      <header className="max-w-6xl mx-auto mb-12 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <motion.div 
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="flex items-center gap-2 mb-2"
          >
            <ShieldCheck className="w-6 h-6 text-accent" />
            <span className="text-sm font-semibold tracking-widest text-accent uppercase">Regulatory Intelligence</span>
          </motion.div>
          <motion.h1 
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1 }}
            className="text-4xl md:text-5xl font-bold tracking-tight mb-2"
          >
            CryoSafe <span className="gradient-text">Compliance PoC</span>
          </motion.h1>
          <motion.p 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.2 }}
            className="text-slate-400 max-w-xl"
          >
            AI-driven operational intelligence and regulatory validation for portable plasma transport units.
          </motion.p>
        </div>

        <div className="flex flex-col gap-4">
          <div className="flex bg-slate-800/50 p-1 rounded-xl border border-white/10 w-fit self-end">
            <button 
              onClick={() => { setMode('logs'); setReport(null); setError(null); }}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${mode === 'logs' ? 'bg-accent text-white shadow-lg' : 'text-slate-400 hover:text-white hover:bg-white/5'}`}
            >
              <FileText className="w-4 h-4" /> Log Analysis
            </button>
            <button 
              onClick={() => { setMode('graph'); setReport(null); setError(null); }}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${mode === 'graph' ? 'bg-accent text-white shadow-lg' : 'text-slate-400 hover:text-white hover:bg-white/5'}`}
            >
              <ImageIcon className="w-4 h-4" /> Graph Analysis
            </button>
          </div>

          {mode === 'graph' && (
            <div className="flex flex-col gap-4 mt-2">
              <select 
                value={selectedImage}
                onChange={(e) => setSelectedImage(e.target.value)}
                className="bg-slate-800/80 border border-white/10 text-white text-sm rounded-xl px-4 py-4 outline-none focus:border-accent transition-colors w-full md:w-fit"
              >
                <option value="compliant_temperature_profile.png">Compliant Profile</option>
                <option value="noncompliant_temperature_profile.png">Non-Compliant Profile</option>
              </select>
              <div className="rounded-xl overflow-hidden border border-white/10 bg-black/40 shadow-inner flex items-center justify-center p-4">
                <img 
                  src={`http://localhost:8000/api/image/${selectedImage}`}
                  alt="Selected Profile"
                  className="max-h-64 object-contain rounded-lg shadow-lg"
                />
              </div>
            </div>
          )}

          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={mode === 'logs' ? analyze : analyzeGraph}
            disabled={loading}
            className="relative group px-8 py-4 bg-accent text-white font-bold rounded-xl overflow-hidden shadow-lg shadow-accent/20 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
          >
            <div className="absolute inset-0 bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity" />
            <div className="flex items-center justify-center gap-3">
              {loading ? (
                <RefreshCw className="w-5 h-5 animate-spin" />
              ) : (
                <Activity className="w-5 h-5" />
              )}
              <span>{loading ? 'Analyzing...' : `Start ${mode === 'logs' ? 'Log' : 'Graph'} Analysis`}</span>
            </div>
          </motion.button>
        </div>
      </header>

      <main className="max-w-6xl mx-auto">
        <AnimatePresence mode="wait">
          {error && (
            <motion.div 
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="p-4 mb-8 glass-card border-red-500/30 flex items-center gap-4 text-red-200 bg-red-500/5"
            >
              <AlertTriangle className="w-6 h-6 text-red-500 flex-shrink-0" />
              <p>{error}</p>
            </motion.div>
          )}

          {!report && !loading && !error && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="py-20 flex flex-col items-center justify-center text-center opacity-50"
            >
              <div className="w-24 h-24 rounded-full bg-slate-800 flex items-center justify-center mb-6 border border-slate-700">
                <Search className="w-10 h-10" />
              </div>
              <h2 className="text-2xl font-medium mb-2">No analysis performed</h2>
              <p className="max-w-xs mx-auto">Click the button above to begin the AI-driven compliance check on the device logs.</p>
            </motion.div>
          )}

          {loading && (
            <motion.div 
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="py-20 flex flex-col items-center justify-center text-center"
            >
              <div className="relative w-32 h-32 mb-8">
                <div className="absolute inset-0 border-4 border-accent/20 rounded-full" />
                <motion.div 
                  className="absolute inset-0 border-4 border-t-accent rounded-full"
                  animate={{ rotate: 360 }}
                  transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
                />
                <Activity className="absolute inset-0 m-auto w-10 h-10 text-accent animate-pulse" />
              </div>
              <h2 className="text-2xl font-bold mb-2">Processing 1,000+ log entries...</h2>
              <p className="text-slate-400">Gemini is correlating log data with regulatory constraints.</p>
            </motion.div>
          )}

          {report && !loading && (
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="grid grid-cols-1 lg:grid-cols-3 gap-8"
            >
              {/* Summary Section */}
              <div className="lg:col-span-1 space-y-6">
                <div className="glass-card p-6 neon-border bg-gradient-to-br from-card to-[#1a1a20]">
                  <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold flex items-center gap-2">
                      <FileText className="w-5 h-5 text-accent" />
                      Executive Summary
                    </h2>
                    {getStatusIcon(report.overall_status)}
                  </div>
                  
                  <div className="mb-6">
                    <div className="text-xs uppercase tracking-widest text-slate-500 mb-1">Status</div>
                    <div className="text-2xl font-bold tracking-tight">{report.overall_status}</div>
                  </div>

                  <p className="text-slate-400 text-sm leading-relaxed mb-6">
                    {report.summary}
                  </p>

                  <div className="grid grid-cols-2 gap-4 pt-6 border-t border-white/5">
                    <div className="bg-white/5 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-accent">{report.violations.length}</div>
                      <div className="text-[10px] uppercase tracking-wider text-slate-500">Violations</div>
                    </div>
                    <div className="bg-white/5 p-3 rounded-lg text-center">
                      <div className="text-2xl font-bold text-red-400">
                        {report.violations.filter(v => v.severity === 'Critical').length}
                      </div>
                      <div className="text-[10px] uppercase tracking-wider text-slate-500">Critical</div>
                    </div>
                  </div>
                </div>

                <div className="glass-card p-6">
                  <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-yellow-400" />
                    Root Cause Analysis
                  </h2>
                  <p className="text-slate-400 text-sm leading-relaxed">
                    {report.root_cause_analysis}
                  </p>
                </div>

                <div className="glass-card p-6">
                  <h2 className="text-lg font-bold mb-4 flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    Recommendations
                  </h2>
                  <ul className="space-y-3">
                    {report.recommendations.map((rec, i) => (
                      <li key={i} className="text-sm text-slate-300 flex items-start gap-3">
                        <div className="w-5 h-5 rounded-full bg-emerald-500/20 text-emerald-500 flex items-center justify-center text-[10px] font-bold flex-shrink-0 mt-0.5">
                          {i + 1}
                        </div>
                        {rec}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Violations List */}
              <div className="lg:col-span-2 space-y-4">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <Activity className="w-6 h-6 text-accent" />
                  Detected Violations
                </h2>
                {report.violations.map((violation, index) => (
                  <motion.div 
                    key={violation.id}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="glass-card overflow-hidden border-l-4 group hover:bg-white/[0.03] transition-colors"
                    style={{ borderLeftColor: violation.severity === 'Critical' ? '#ef4444' : violation.severity === 'Major' ? '#f59e0b' : '#eab308' }}
                  >
                    <div className="p-6">
                      <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
                        <div className="flex items-center gap-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-widest border ${getSeverityColor(violation.severity)}`}>
                            {violation.severity}
                          </span>
                          <h3 className="text-lg font-bold">{violation.id}</h3>
                        </div>
                        <div className="text-xs text-slate-500 italic">Regulatory Reference: CryoSafe Standard v1.2</div>
                      </div>
                      
                      <p className="text-slate-300 mb-6 font-medium leading-relaxed">
                        {violation.description}
                      </p>

                      <div className="grid md:grid-cols-2 gap-6">
                        <div>
                          <div className="text-[10px] uppercase tracking-widest text-slate-500 mb-3 font-bold">Evidence from Logs</div>
                          <div className="space-y-2">
                            {violation.evidence.map((ev, i) => (
                              <div key={i} className="text-xs bg-black/40 p-2 rounded border border-white/5 font-mono text-slate-400 flex items-center gap-2">
                                <ChevronRight className="w-3 h-3 text-accent" />
                                {ev}
                              </div>
                            ))}
                          </div>
                        </div>
                        <div>
                          <div className="text-[10px] uppercase tracking-widest text-slate-500 mb-3 font-bold">Regulatory Impact</div>
                          <p className="text-xs text-slate-400 bg-white/5 p-3 rounded-lg border border-white/5 leading-relaxed">
                            {violation.impact}
                          </p>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <footer className="max-w-6xl mx-auto mt-20 pt-8 border-t border-white/5 text-center text-slate-600 text-xs">
        <p>© 2026 CryoSafe Medical Systems — Compliance Analysis PoC v1.0.0</p>
        <p className="mt-1 uppercase tracking-widest">Confidential — Internal Use Only</p>
      </footer>
    </div>
  );
};

export default App;
