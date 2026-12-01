import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { 
  Target, Sparkles, CheckCircle2, TrendingUp, Building2, 
  Map, Loader2, AlertCircle, ArrowRight 
} from 'lucide-react';

export default function SkillGap() {
  const { user } = useAuth();
  const navigate = useNavigate();

  // Form inputs
  const [role, setRole] = useState('Full stack developer');
  const [skillsInput, setSkillsInput] = useState('React, JavaScript');

  // State
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');
  const [saveStatus, setSaveStatus] = useState(''); // 'saving', 'saved', ''

  // Quick chips to easily add skills
  const popularSkills = ['React', 'Node.js', 'Python', 'TypeScript', 'Docker', 'AWS'];

  const addSkillChip = (skill) => {
    const current = skillsInput.split(',').map((s) => s.trim()).filter(Boolean);
    if (!current.includes(skill)) {
      setSkillsInput([...current, skill].join(', '));
    }
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setError('');
    setResults(null);
    setLoading(true);

    const userSkills = skillsInput.split(',').map((s) => s.trim()).filter(Boolean);

    try {
      const res = await api.post('/skill-gap/', {
        role: role.trim(),
        skills: userSkills,
      });

      if (res.data.success) {
        setResults(res.data.data);
      }
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to analyze skill gap. Please ensure your backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const handleSavePath = async () => {
    if (!user) {
      alert("Please log in to save your learning path.");
      navigate('/login');
      return;
    }

    setSaveStatus('saving');
    try {
      const res = await api.post('/paths/', {
        target_role: role.trim(),
        missing_skills: results.skills_missing || [],
        ai_roadmap: results.ai_roadmap || '',
      });

      if (res.status === 201 || res.data.success) {
        setSaveStatus('saved');
        setTimeout(() => setSaveStatus(''), 4000);
      }
    } catch (err) {
      const msg = err.response?.data?.message || err.response?.data?.detail || "Could not save learning path.";
      alert(msg);
      setSaveStatus('');
    }
  };

  const scoreCards = results
    ? [
        { label: 'Match Score', value: `${results.match_percentage}%`, icon: Target, color: 'bg-orange-50 text-orange-600' },
        { label: 'Verified Skills', value: results.skills_you_have?.length || 0, icon: CheckCircle2, color: 'bg-emerald-50 text-emerald-600' },
        { label: 'Jobs Analyzed', value: results.total_jobs_analyzed, icon: TrendingUp, color: 'bg-blue-50 text-blue-600' },
      ]
    : [];

  return (
    <div className="max-w-5xl mx-auto px-6 py-10 space-y-8">
      
      {/* 1. HEADER */}
      <div className="text-center max-w-2xl mx-auto space-y-2">
        <h1 className="text-3xl font-extrabold text-slate-900">Benchmark Your Tech Skills</h1>
        <p className="text-slate-600 text-sm sm:text-base">
          Compare your current skillset against live job requirements and get an AI-tailored career roadmap.
        </p>
      </div>

      {/* 2. ANALYZER FORM CARD */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-5">
        <form onSubmit={handleAnalyze} className="space-y-5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Target Career Role
            </label>
            <input
              type="text"
              required
              value={role}
              onChange={(e) => setRole(e.target.value)}
              placeholder="e.g. Full stack developer, Frontend developer"
              className="w-full px-4 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 focus:bg-white"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Your Current Skills (Comma separated)
            </label>
            <input
              type="text"
              required
              value={skillsInput}
              onChange={(e) => setSkillsInput(e.target.value)}
              placeholder="React, JavaScript, Node.js, SQL"
              className="w-full px-4 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 focus:bg-white"
            />

            <div className="mt-2.5 flex flex-wrap items-center gap-2 text-xs">
              <span className="text-slate-400">Quick add:</span>
              {popularSkills.map((skill) => (
                <button
                  type="button"
                  key={skill}
                  onClick={() => addSkillChip(skill)}
                  className="px-2.5 py-1 bg-slate-100 hover:bg-orange-50 hover:text-orange-600 text-slate-600 rounded-md border border-slate-200"
                >
                  + {skill}
                </button>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-orange-500 hover:bg-orange-600 text-white font-semibold rounded-xl text-sm flex items-center justify-center gap-2 disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                <span>Analyzing market demand & generating roadmap...</span>
              </>
            ) : (
              <>
                <span>Analyze Skill Gap</span>
                <ArrowRight size={18} />
              </>
            )}
          </button>
        </form>

        {error && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-600 text-sm flex items-center gap-2">
            <AlertCircle size={18} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* 3. RESULTS DASHBOARD */}
      {results && (
        <div className="space-y-6">
          
          {/* Top Score Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {scoreCards.map(({ label, value, icon: Icon, color }) => (
              <div key={label} className="bg-white p-5 rounded-xl border border-slate-200 flex items-center justify-between">
                <div>
                  <p className="text-xs font-semibold text-slate-500">{label}</p>
                  <h3 className="text-3xl font-extrabold text-slate-900 mt-1">{value}</h3>
                </div>
                <div className={`w-12 h-12 rounded-xl ${color} flex items-center justify-center`}>
                  <Icon size={22} />
                </div>
              </div>
            ))}
          </div>

          {/* Hiring Companies Context */}
          {results.top_companies?.length > 0 && (
            <div className="bg-white p-5 rounded-xl border border-slate-200 flex items-center gap-2.5 flex-wrap">
              <div className="flex items-center gap-1.5 text-xs font-bold text-slate-500">
                <Building2 size={16} />
                <span>Active Employers:</span>
              </div>
              {results.top_companies.map((company, idx) => (
                <span key={idx} className="px-2.5 py-1 bg-slate-50 border border-slate-200 rounded-md text-xs font-medium text-slate-700">
                  {company}
                </span>
              ))}
            </div>
          )}

          {/* Missing Skills Priority Table */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="p-5 border-b border-slate-100 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Priority Skills to Learn</h2>
                <p className="text-xs text-slate-500">Ranked by demand in matching job postings</p>
              </div>

              <button
                onClick={handleSavePath}
                disabled={saveStatus === 'saving' || saveStatus === 'saved'}
                className={`px-4 py-2 rounded-lg text-sm font-semibold flex items-center gap-2 ${
                  saveStatus === 'saved'
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-300'
                    : 'bg-orange-500 hover:bg-orange-600 text-white'
                }`}
              >
                {saveStatus === 'saved' ? (
                  <>
                    <CheckCircle2 size={16} />
                    <span>Saved to My Learning Path!</span>
                  </>
                ) : saveStatus === 'saving' ? (
                  <>
                    <Loader2 size={16} className="animate-spin" />
                    <span>Saving...</span>
                  </>
                ) : (
                  <>
                    <Map size={16} />
                    <span>Save to My Learning Path</span>
                  </>
                )}
              </button>
            </div>

            <div className="divide-y divide-slate-100">
              {results.skills_missing?.map((item, idx) => (
                <div key={idx} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-slate-900">{item.skill}</span>
                      <span
                        className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                          item.priority === 'CRITICAL'
                            ? 'bg-red-50 text-red-600 border-red-200'
                            : item.priority === 'HIGH'
                            ? 'bg-orange-50 text-orange-600 border-orange-200'
                            : 'bg-slate-100 text-slate-600 border-slate-200'
                        }`}
                      >
                        {item.priority}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500">Timeline: {item.estimated_time}</p>
                  </div>
                  <span className="text-xs font-semibold text-slate-500">{item.percentage}% of matching jobs</span>
                </div>
              ))}
            </div>
          </div>

          {/* AI Career Mentor Roadmap */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <Sparkles size={20} className="text-orange-500" />
              <h2 className="text-xl font-bold text-slate-900">Your AI Career Roadmap</h2>
            </div>

            <div className="text-slate-700 text-sm leading-relaxed space-y-3">
              <ReactMarkdown>{results.ai_roadmap}</ReactMarkdown>
            </div>
          </div>

        </div>
      )}

    </div>
  );
}