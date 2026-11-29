import React from "react";
import {Link, useNavigate} from 'react-router-dom';
import {useAuth} from '../context/AuthContext'
import { Sparkles,LogOut, User } from "lucide-react";

export default function Navbar(){
    const {user, logout} = useAuth();
    const navigate = useNavigate();
    
    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    return (
    <nav className="bg-white border-b border-slate-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        
        {/* 1. Brand Logo */}
        <Link to="/" className="flex items-center gap-2 font-bold text-xl text-slate-900">
          <div className="p-1.5 bg-orange-50 text-orange-600 rounded-lg border border-orange-200">
            <Sparkles size={20} />
          </div>
          <span>Skill<span className="text-orange-500">Pulse</span></span>
        </Link>

        {/* 2. Navigation Links */}
        <div className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
          <Link to="/" className="hover:text-orange-600 transition-colors">Market Insights</Link>
          <Link to="/skill-gap" className="hover:text-orange-600 transition-colors">Skill Gap Analyzer</Link>
          <Link to="/learning-path" className="hover:text-orange-600 transition-colors">Learning Path</Link>
        </div>

        {/* 3. Auth Actions (Swaps dynamically based on login state) */}
        <div className="flex items-center gap-3">
          {user ? (
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-700 bg-slate-50 px-3 py-1.5 rounded-lg border border-slate-200">
                <User size={16} className="text-orange-500" />
                <span>{user.name || user.email}</span>
              </div>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-red-600 transition-colors px-2 py-1"
                title="Log out"
              >
                <LogOut size={16} />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-3 text-sm">
              <Link 
                to="/login" 
                className="font-medium text-slate-600 hover:text-slate-900 px-3 py-2 transition-colors"
              >
                Log In
              </Link>
              <Link 
                to="/signup" 
                className="font-medium bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded-lg transition-colors shadow-sm"
              >
                Get Started
              </Link>
            </div>
          )}
        </div>

      </div>
    </nav>
  );

}