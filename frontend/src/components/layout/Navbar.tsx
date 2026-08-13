import React, { useState } from 'react';
import { Search, Bell, Globe, Menu, Shield } from 'lucide-react';
import { useLanguage } from '../../context/LanguageContext';
import { useNavigate } from 'react-router-dom';

interface NavbarProps {
  onMobileMenuToggle: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ onMobileMenuToggle }) => {
  const { language, toggleLanguage, isMarathi } = useLanguage();
  const [globalSearch, setGlobalSearch] = useState('');
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const navigate = useNavigate();

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (globalSearch.trim()) {
      navigate(`/ai-assistant?query=${encodeURIComponent(globalSearch.trim())}`);
    }
  };

  return (
    <header className="sticky top-0 z-30 h-16 bg-white/90 backdrop-blur-md border-b border-slate-200/80 px-4 lg:px-8 flex items-center justify-between shadow-2xs">
      {/* Left: Mobile Menu Toggle & Global Search */}
      <div className="flex items-center space-x-4 flex-1 max-w-xl">
        <button
          onClick={onMobileMenuToggle}
          className="p-2 rounded-lg text-slate-600 hover:bg-slate-100 lg:hidden"
          title="Open Menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <form onSubmit={handleSearchSubmit} className="relative flex-1 hidden sm:block">
          <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={globalSearch}
            onChange={(e) => setGlobalSearch(e.target.value)}
            placeholder={
              isMarathi
                ? 'शासकीय निर्णय, परिपत्रके किंवा एआय शोधा...'
                : 'Search Government Resolutions, Gazettes, or Ask AI...'
            }
            className="w-full pl-10 pr-4 py-2 bg-slate-100/80 hover:bg-slate-100 focus:bg-white text-sm text-slate-800 placeholder-slate-400 rounded-full border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-600/30 focus:border-blue-600 transition-all"
          />
        </form>
      </div>

      {/* Right: Actions */}
      <div className="flex items-center space-x-3">
        {/* Language Switch Button */}
        <button
          onClick={toggleLanguage}
          className="flex items-center space-x-2 px-3 py-1.5 rounded-full bg-slate-100 hover:bg-slate-200/80 border border-slate-200 text-slate-700 text-xs font-semibold transition-colors"
          title="Toggle Language"
        >
          <Globe className="w-4 h-4 text-blue-700" />
          <span className="uppercase font-mono tracking-wider">{language}</span>
          <span className="text-[10px] text-slate-500 font-normal">
            ({isMarathi ? 'मराठी' : 'EN'})
          </span>
        </button>

        {/* Notifications Button */}
        <div className="relative">
          <button
            onClick={() => setNotificationsOpen(!notificationsOpen)}
            className="p-2 rounded-full text-slate-600 hover:bg-slate-100 relative transition-colors"
            title="Notifications"
          >
            <Bell className="w-5 h-5" />
            <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-orange-500 ring-2 ring-white" />
          </button>

          {notificationsOpen && (
            <div className="absolute right-0 mt-2 w-80 bg-white rounded-xl shadow-xl border border-slate-200 py-2 z-50 animate-in fade-in slide-in-from-top-2 duration-200">
              <div className="px-4 py-2 border-b border-slate-100 flex items-center justify-between">
                <span className="font-semibold text-xs text-slate-800">Notifications</span>
                <span className="text-[10px] bg-orange-100 text-orange-800 font-bold px-2 py-0.5 rounded-full">
                  System Live
                </span>
              </div>
              <div className="px-4 py-3 text-xs text-slate-600 space-y-2">
                <div className="p-2 rounded-lg bg-blue-50/70 border border-blue-100">
                  <p className="font-medium text-blue-900">Official Devanagari Unicode Engine Active</p>
                  <p className="text-[11px] text-blue-700 mt-0.5">HarfBuzz complex script text shaping enabled for Marathi GR PDFs.</p>
                </div>
                <div className="p-2 rounded-lg bg-slate-50 border border-slate-100">
                  <p className="font-medium text-slate-800">Gemini 3.6 Flash Active</p>
                  <p className="text-[11px] text-slate-500 mt-0.5">AI Assistant & Conflict Analysis engine connected.</p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Official Officer Profile */}
        <div className="flex items-center space-x-2.5 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-blue-900 text-amber-400 border border-amber-500/40 flex items-center justify-center font-bold text-xs shadow-xs">
            <Shield className="w-4 h-4 text-amber-400" />
          </div>
          <div className="hidden md:flex flex-col">
            <span className="text-xs font-bold text-slate-800 leading-tight">
              {isMarathi ? 'प्रशासकीय अधिकारी' : 'Administrative Officer'}
            </span>
            <span className="text-[10px] text-slate-500 leading-tight">
              {isMarathi ? 'मंत्रालय, मुंबई' : 'Mantralaya, Mumbai'}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
};
