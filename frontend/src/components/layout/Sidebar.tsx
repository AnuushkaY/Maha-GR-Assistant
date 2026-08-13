import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Landmark,
  Bot,
  FileEdit,
  UploadCloud,
  Grid,
  ChevronLeft,
  ChevronRight,
  ShieldCheck,
} from 'lucide-react';
import { useLanguage } from '../../context/LanguageContext';

interface SidebarProps {
  collapsed: boolean;
  setCollapsed: (collapsed: boolean) => void;
  mobileOpen: boolean;
  setMobileOpen: (open: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  collapsed,
  setCollapsed,
  mobileOpen,
  setMobileOpen,
}) => {
  const { isMarathi } = useLanguage();

  const navItems = [
    {
      path: '/',
      label: isMarathi ? 'डॅशबोर्ड' : 'Dashboard',
      icon: LayoutDashboard,
    },
    {
      path: '/government-grs',
      label: isMarathi ? 'शासकीय शासन निर्णय' : 'Government GRs',
      icon: Landmark,
    },
    {
      path: '/ai-assistant',
      label: isMarathi ? 'एआय सहाय्यक' : 'AI Assistant',
      icon: Bot,
      badge: 'AI',
    },
    {
      path: '/draft-gr',
      label: isMarathi ? 'जीआर मसुदा' : 'Draft GRs',
      icon: FileEdit,
    },
    {
      path: '/upload-gr',
      label: isMarathi ? 'जीआर अपलोड करा' : 'Upload GRs',
      icon: UploadCloud,
    },
    {
      path: '/services',
      label: isMarathi ? 'सेवा व सुविधा' : 'Services',
      icon: Grid,
    },
  ];

  return (
    <>
      {/* Mobile backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/60 backdrop-blur-xs lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar container */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-40 bg-slate-950 text-slate-100 border-r border-slate-800 transition-all duration-300 flex flex-col ${
          collapsed ? 'w-20' : 'w-64'
        } ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Sidebar Header */}
        <div className="h-16 flex items-center justify-between px-4 border-b border-slate-800 bg-slate-900/60">
          <div className="flex items-center space-x-3 overflow-hidden">
            {/* Maharashtra Government Emblem Placeholder Icon / Seal */}
            <div className="w-10 h-10 rounded-lg bg-orange-600/20 border border-orange-500/30 flex items-center justify-center text-orange-500 font-bold shrink-0">
              <ShieldCheck className="w-6 h-6" />
            </div>
            {!collapsed && (
              <div className="flex flex-col">
                <span className="font-extrabold tracking-wider text-sm bg-gradient-to-r from-orange-400 via-amber-200 to-white bg-clip-text text-transparent">
                  MAHA-GR ALIGN
                </span>
                <span className="text-[10px] text-slate-400 font-medium tracking-tight">
                  {isMarathi ? 'महाराष्ट्र शासन पोर्टल' : 'GOVERNMENT OF MAHARASHTRA'}
                </span>
              </div>
            )}
          </div>

          {/* Desktop Toggle Button */}
          <button
            onClick={() => setCollapsed(!collapsed)}
            className="hidden lg:flex p-1.5 rounded-lg bg-slate-900 text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        {/* Navigation Items */}
        <nav className="flex-1 px-3 py-4 space-y-1.5 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center space-x-3 px-3.5 py-3 rounded-xl font-medium text-sm transition-all group relative ${
                    isActive
                      ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/30 font-semibold'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900/80'
                  }`
                }
              >
                <Icon className="w-5 h-5 shrink-0 transition-transform group-hover:scale-110" />
                {!collapsed && (
                  <span className={`truncate ${isMarathi ? 'lang-marathi' : ''}`}>
                    {item.label}
                  </span>
                )}

                {item.badge && !collapsed && (
                  <span className="ml-auto px-1.5 py-0.5 rounded text-[10px] font-bold bg-orange-500/20 text-orange-400 border border-orange-500/30">
                    {item.badge}
                  </span>
                )}

                {/* Collapsed Tooltip */}
                {collapsed && (
                  <div className="absolute left-full ml-3 px-2.5 py-1 bg-slate-900 text-slate-100 text-xs rounded-md shadow-xl whitespace-nowrap opacity-0 group-hover:opacity-100 pointer-events-none transition-opacity z-50 border border-slate-800">
                    {item.label}
                  </div>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* Sidebar Footer / Govt Official Status */}
        <div className="p-3 border-t border-slate-900 bg-slate-950/80">
          {!collapsed ? (
            <div className="bg-slate-900/90 rounded-lg p-3 border border-slate-800/80 text-xs space-y-1">
              <div className="flex items-center space-x-2 text-emerald-400 font-semibold">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                <span>Backend Connected</span>
              </div>
              <p className="text-slate-400 text-[11px]">FastAPI + ChromaDB + Gemini 3.6 Flash</p>
            </div>
          ) : (
            <div className="flex justify-center">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" title="Backend Live" />
            </div>
          )}
        </div>
      </aside>
    </>
  );
};
