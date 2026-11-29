import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { 
  Map, CheckCircle2, PlayCircle, Lock, Trash2, 
  PlusCircle, Sparkles, Loader2, ArrowRight 
} from 'lucide-react';

export default function LearningPath() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [paths, setPaths] = useState([]);
  const [activeIdx, setActiveIdx] = useState(0);
  const [loading, setLoading] = useState(true);

  // Fetch saved paths from Django on load
  useEffect(() => {
    if (!user) {
      setLoading(false);
      return;
    }

    api.get('/paths/')
      .then((res) => {
        const data = Array.isArray(res.data) ? res.data : res.data?.data || [];
        setPaths(data);
      })
      .catch((err) => console.error("Error fetching paths:", err))
      .finally(() => setLoading(false));
  }, [user]);

  // Handle Mark Step as Done
  const handleMarkAsDone = async (pathId, stepId, totalSteps) => {
    const currentPath = paths[activeIdx];
    const prevDone = currentPath.completed_steps || [];
    const newDone = [...new Set([...prevDone, stepId])];
    const newProgress = Math.round((newDone.length / totalSteps) * 100);

    // 1. Optimistic UI update (updates instantly on screen)
    const updatedPaths = paths.map((p, idx) => {
      if (idx !== activeIdx) return p;
      return {
        ...p,
        completed_steps: newDone,
        progress: newProgress,
      };
    });
    setPaths(updatedPaths);

    // 2. Persist to PostgreSQL database
    try {
      await api.put(`/paths/${pathId}/progress/`, {
        completed_steps: newDone,
        progress: newProgress,
      });
    } catch (err) {
      console.error("Error saving step progress:", err);
      alert("Failed to save progress to database.");
    }
  };

  // Handle Delete Path
  const handleDeletePath = async (pathId) => {
    if (!window.confirm("Are you sure you want to delete this learning track?")) return;

    try {
      await api.delete(`/paths/${pathId}/`);
      const remaining = paths.filter((p) => p.id !== pathId);
      setPaths(remaining);
      setActiveIdx(0);
    } catch (err) {
      console.error("Error deleting path:", err);
      alert("Could not delete path.");
    }
  };

  // 1. Unauthenticated State
  if (!user) {
    return (
      <div className="max-w-md mx-auto my-20 p-8 bg-white rounded-2xl border border-slate-200 text-center space-y-4 shadow-sm">
        <div className="w-12 h-12 bg-orange-50 text-orange-600 rounded-xl flex items-center justify-center mx-auto">
          <Map size={24} />
        </div>
        <h2 className="text-xl font-bold text-slate-900">Sign in to view your learning paths</h2>
        <p className="text-sm text-slate-500">Your personalized career tracks are saved to your account.</p>
        <Link
          to="/login"
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-orange-500 hover:bg-orange-600 text-white font-semibold rounded-xl text-sm transition-all"
        >
          <span>Sign In</span>
          <ArrowRight size={16} />
        </Link>
      </div>
    );
  }

  // 2. Loading State
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-32 text-slate-400 space-y-3">
        <Loader2 size={32} className="animate-spin text-orange-500" />
        <p className="text-sm font-medium">Loading your career roadmap tracks...</p>
      </div>
    );
  }

  // 3. Empty State (No paths saved yet)
  if (paths.length === 0) {
    return (
      <div className="max-w-lg mx-auto my-20 p-10 bg-white rounded-2xl border border-slate-200 text-center space-y-4 shadow-sm">
        <div className="w-14 h-14 bg-orange-50 text-orange-600 rounded-2xl flex items-center justify-center mx-auto border border-orange-200">
          <Map size={28} />
        </div>
        <h2 className="text-2xl font-bold text-slate-900">No Learning Paths Saved Yet</h2>
        <p className="text-slate-500 text-sm max-w-sm mx-auto">
          Run a Skill Gap analysis for your target role and save your custom AI roadmap here!
        </p>
        <Link
          to="/skill-gap"
          className="inline-flex items-center gap-2 px-6 py-3 bg-orange-500 hover:bg-orange-600 text-white font-semibold rounded-xl text-sm transition-all shadow-sm"
        >
          <PlusCircle size={18} />
          <span>Analyze a Role Now</span>
        </Link>
      </div>
    );
  }

  const current = paths[activeIdx] || paths[0];
  const completedList = current.completed_steps || [];

  return (
    <div className="max-w-4xl mx-auto px-6 py-12 space-y-10">
      
      {/* Track Switcher Tabs (If user has multiple paths) */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-200">
        <div className="flex items-center gap-2 overflow-x-auto pb-2 sm:pb-0">
          {paths.map((p, idx) => (
            <button
              key={p.id}
              onClick={() => setActiveIdx(idx)}
              className={`px-4 py-2 rounded-xl text-sm font-semibold whitespace-nowrap transition-all ${
                activeIdx === idx
                  ? 'bg-orange-500 text-white shadow-sm'
                  : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {p.target_role}
            </button>
          ))}
        </div>

        <button
          onClick={() => handleDeletePath(current.id)}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-red-600 transition-colors self-end sm:self-auto px-2 py-1"
        >
          <Trash2 size={16} />
          <span>Delete Track</span>
        </button>
      </div>

      {/* Header Progress Card */}
      <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-orange-600">Active Career Track</span>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 mt-0.5">{current.target_role}</h1>
          </div>
          <div className="text-right">
            <span className="text-3xl font-black text-slate-900">{current.progress}%</span>
            <p className="text-xs text-slate-500">Completed</p>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="w-full h-3 bg-slate-100 rounded-full overflow-hidden">
          <div
            className="h-full bg-orange-500 rounded-full transition-all duration-500"
            style={{ width: `${current.progress}%` }}
          />
        </div>
      </div>

      {/* Phase Timeline Checklist */}
      <div className="space-y-4">
        <h2 className="text-xl font-bold text-slate-900">Curriculum Phases</h2>

        <div className="space-y-4">
          {current.steps?.map((step, idx) => {
            const isDone = completedList.includes(step.id);
            const isPriorDone = idx === 0 || completedList.includes(current.steps[idx - 1].id);
            const isActive = !isDone && isPriorDone;
            const isLocked = !isDone && !isPriorDone;

            return (
              <div
                key={step.id}
                className={`p-6 rounded-2xl border transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                  isDone
                    ? 'bg-emerald-50/40 border-emerald-200'
                    : isActive
                    ? 'bg-white border-orange-300 shadow-sm ring-1 ring-orange-200'
                    : 'bg-slate-50 border-slate-200 opacity-60'
                }`}
              >
                {/* Left: Step Info */}
                <div className="flex items-start gap-4">
                  <div className="mt-0.5 shrink-0">
                    {isDone ? (
                      <CheckCircle2 size={24} className="text-emerald-600" />
                    ) : isActive ? (
                      <PlayCircle size={24} className="text-orange-500" />
                    ) : (
                      <Lock size={24} className="text-slate-400" />
                    )}
                  </div>

                  <div className="space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <h3 className={`text-base font-bold ${isLocked ? 'text-slate-500' : 'text-slate-900'}`}>
                        Phase {step.id}: {step.title}
                      </h3>
                      <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
                        {step.duration}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500">{step.description}</p>
                  </div>
                </div>

                {/* Right: Action Button */}
                <div>
                  {isDone ? (
                    <span className="text-xs font-bold text-emerald-700 bg-emerald-100 px-3 py-1.5 rounded-lg flex items-center gap-1">
                      <CheckCircle2 size={14} /> Completed
                    </span>
                  ) : isActive ? (
                    <button
                      onClick={() => handleMarkAsDone(current.id, step.id, current.steps.length)}
                      className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white text-xs font-bold rounded-lg shadow-sm transition-all"
                    >
                      Mark as Done
                    </button>
                  ) : (
                    <span className="text-xs font-medium text-slate-400">Locked</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Full AI Roadmap Viewer for this Track */}
      {current.ai_roadmap && (
        <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
            <Sparkles size={20} className="text-orange-500" />
            <h3 className="text-lg font-bold text-slate-900">Complete AI Transition Guide</h3>
          </div>
          <div className="prose prose-slate max-w-none text-xs sm:text-sm text-slate-700 leading-relaxed">
            <ReactMarkdown>{current.ai_roadmap}</ReactMarkdown>
          </div>
        </div>
      )}

    </div>
  );
}