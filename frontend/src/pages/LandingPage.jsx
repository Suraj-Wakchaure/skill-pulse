import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import { Briefcase, Code2, Layers, TrendingUp, ArrowRight, Trophy } from 'lucide-react';

export default function LandingPage() {
  const [stats, setStats] = useState(null);
  const [topSkills, setTopSkills] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Fetch live market analytics in parallel
    Promise.all([
      api.get('/stats/'),
      api.get('/skills/top/'),
      api.get('/categories/')
    ])
      .then(([statsRes, skillsRes, catRes]) => {
        if (statsRes.data.success) setStats(statsRes.data.data);
        if (skillsRes.data.success) setTopSkills(skillsRes.data.data.slice(0, 6));
        if (catRes.data.success) setCategories(catRes.data.data);
      })
      .catch((err) => console.error("Error fetching landing data:", err))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-16 pb-20">
      
      {/* 1. HERO SECTION */}
      <section className="pt-20 pb-12 px-6 text-center max-w-4xl mx-auto">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-orange-50 border border-orange-200 text-orange-600 text-xs font-semibold uppercase tracking-wider mb-6">
          <span>AI-Powered Tech Labor Intelligence</span>
        </div>
        
        <h1 className="text-4xl sm:text-5xl md:text-6xl font-extrabold text-slate-900 tracking-tight leading-tight">
          Discover Market Demand. <br className="hidden sm:block" />
          <span className="text-orange-500">Bridge Your Tech Gap.</span>
        </h1>
        
        <p className="mt-6 text-lg sm:text-xl text-slate-600 max-w-2xl mx-auto leading-relaxed">
          SkillPulse analyzes live hiring trends, extracts critical skills using AI, and generates step-by-step career roadmaps tailored to companies hiring today.
        </p>

        <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link
            to="/skill-gap"
            className="w-full sm:w-auto flex items-center justify-center gap-2 px-6 py-3.5 bg-orange-500 hover:bg-orange-600 text-white font-semibold rounded-xl shadow-sm hover:shadow transition-all"
          >
            <span>Analyze Your Skill Gap</span>
            <ArrowRight size={18} />
          </Link>
          <Link
            to="/signup"
            className="w-full sm:w-auto px-6 py-3.5 bg-white hover:bg-slate-50 text-slate-700 font-semibold rounded-xl border border-slate-200 transition-all shadow-sm"
          >
            Create Free Account
          </Link>
        </div>
      </section>

      {/* 2. LIVE METRICS GRID */}
      <section className="max-w-6xl mx-auto px-6">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6">
          
          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div className="w-10 h-10 bg-blue-50 text-blue-600 rounded-xl flex items-center justify-center mb-4">
              <Briefcase size={20} />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-500">Jobs Analyzed</p>
              <h3 className="text-3xl font-bold text-slate-900 mt-1">
                {loading ? "..." : stats?.totalJobs || 0}
              </h3>
            </div>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div className="w-10 h-10 bg-orange-50 text-orange-600 rounded-xl flex items-center justify-center mb-4">
              <Code2 size={20} />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-500">Unique Skills</p>
              <h3 className="text-3xl font-bold text-slate-900 mt-1">
                {loading ? "..." : stats?.uniqueSkills || 0}
              </h3>
            </div>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div className="w-10 h-10 bg-emerald-50 text-emerald-600 rounded-xl flex items-center justify-center mb-4">
              <Layers size={20} />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-500">Tech Domains</p>
              <h3 className="text-3xl font-bold text-slate-900 mt-1">
                {loading ? "..." : stats?.totalCategories || 0}
              </h3>
            </div>
          </div>

          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
            <div className="w-10 h-10 bg-amber-50 text-amber-600 rounded-xl flex items-center justify-center mb-4">
              <TrendingUp size={20} />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-500">Avg Skills / Job</p>
              <h3 className="text-3xl font-bold text-slate-900 mt-1">
                {loading ? "..." : stats?.avgSkillsPerJob || 0}
              </h3>
            </div>
          </div>

        </div>
      </section>

      {/* 3. TOP IN-DEMAND SKILLS & CATEGORIES */}
      <section className="max-w-6xl mx-auto px-6 grid grid-cols-1 lg:grid-cols-2 gap-8">
        
        {/* Left Column: Top Skills Demand Bars */}
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm">
          <div className="flex items-center gap-2 mb-6">
            <Trophy className="text-orange-500" size={22} />
            <h2 className="text-xl font-bold text-slate-900">Top Market Technologies</h2>
          </div>

          <div className="space-y-4">
            {loading ? (
              <p className="text-sm text-slate-400">Loading market demand...</p>
            ) : (
              topSkills.map((item) => (
                <div key={item.skill} className="space-y-1.5">
                  <div className="flex justify-between text-sm font-semibold">
                    <span className="text-slate-800">{item.skill}</span>
                    <span className="text-slate-500">{item.percentage} ({item.jobs} jobs)</span>
                  </div>
                  {/* Clean Visual Progress Bar */}
                  <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-orange-500 rounded-full transition-all duration-500"
                      style={{ width: item.percentage }}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Column: Market Categories Breakdown */}
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Layers className="text-orange-500" size={22} />
              <h2 className="text-xl font-bold text-slate-900">Demand by Domain</h2>
            </div>
            <p className="text-sm text-slate-500 mb-6">
              Distribution of required competencies across current hiring posts.
            </p>

            <div className="flex flex-wrap gap-2.5">
              {loading ? (
                <p className="text-sm text-slate-400">Loading domains...</p>
              ) : (
                categories.map((cat) => (
                  <div
                    key={cat.category}
                    className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-50 border border-slate-200 text-sm font-medium text-slate-700 hover:border-orange-300 transition-colors"
                  >
                    <span>{cat.category}</span>
                    <span className="px-2 py-0.5 rounded-full bg-orange-100 text-orange-700 text-xs font-bold">
                      {cat.mentions}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="mt-8 pt-6 border-t border-slate-100">
            <Link
              to="/skill-gap"
              className="text-sm font-semibold text-orange-600 hover:text-orange-700 flex items-center gap-1.5"
            >
              <span>See where your skills stand against these domains</span>
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>

      </section>

    </div>
  );
}