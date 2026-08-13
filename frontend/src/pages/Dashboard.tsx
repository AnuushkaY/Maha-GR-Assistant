import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Search,
  FileEdit,
  UploadCloud,
  Bot,
  Building2,
  FileText,
  CheckCircle,
  Sparkles,
  ArrowRight,
  TrendingUp,
  ShieldAlert,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export const Dashboard: React.FC = () => {
  const { isMarathi } = useLanguage();
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');

  const handleHeroSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/ai-assistant?query=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  const statCards = [
    {
      title: isMarathi ? 'शासकीय विभाग' : 'Departments',
      value: '14+',
      subtitle: isMarathi ? 'सक्रिय प्रशासकीय विभाग' : 'Active Administrative Depts',
      icon: Building2,
      color: 'from-blue-600 to-blue-800',
    },
    {
      title: isMarathi ? 'शासन निर्णय (GRs)' : 'Government Resolutions',
      value: '185+',
      subtitle: isMarathi ? 'डिजिटल अनुक्रमित व जतन' : 'Indexed & Searchable',
      icon: FileText,
      color: 'from-amber-600 to-orange-700',
    },
    {
      title: isMarathi ? 'अपलोड केलेले दस्तऐवज' : 'Uploaded Documents',
      value: '64+',
      subtitle: isMarathi ? 'ओसीआर व संघर्ष तपासलेले' : 'OCR & Conflict Scanned',
      icon: UploadCloud,
      color: 'from-emerald-600 to-teal-800',
    },
    {
      title: isMarathi ? 'तयार केलेले मसुदे' : 'Generated Drafts',
      value: '92+',
      subtitle: isMarathi ? 'एआय द्वारे जनरेट केलेले' : 'AI Gazette Format Generated',
      icon: Sparkles,
      color: 'from-purple-600 to-indigo-800',
    },
  ];

  return (
    <div className="space-y-8 pb-8">
      {/* Hero Section */}
      <div className="relative rounded-2xl overflow-hidden shadow-2xl min-h-[420px] flex items-center">
        {/* Background Image: Mumbai Mantralaya */}
        <div
          className="absolute inset-0 bg-cover bg-center transition-transform duration-700 hover:scale-105"
          style={{ backgroundImage: "url('/mantralaya.png')" }}
        />

        {/* Dark Overlay */}
        <div className="absolute inset-0 bg-gradient-to-r from-slate-950/95 via-slate-900/90 to-slate-950/80 backdrop-blur-[2px]" />

        {/* Content */}
        <div className="relative z-10 p-6 md:p-12 w-full max-w-4xl text-white space-y-6">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-orange-500/20 border border-orange-500/40 text-orange-400 text-xs font-semibold"
          >
            <Sparkles className="w-4 h-4" />
            <span>
              {isMarathi
                ? 'महाराष्ट्र शासन — कृत्रिम बुद्धिमत्ता आधारित प्रणाली'
                : 'Government of Maharashtra AI Portal'}
            </span>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="space-y-2"
          >
            <h1 className="text-3xl sm:text-5xl font-black tracking-tight text-white uppercase">
              MAHA-GR ALIGN
            </h1>
            <p className="text-lg sm:text-xl text-slate-300 font-medium max-w-2xl">
              {isMarathi
                ? 'महाराष्ट्र शासन निर्णय सहाय्यक व एआय आधारित विश्लेषक प्रणाली'
                : 'AI Powered Maharashtra Government Resolution Portal'}
            </p>
          </motion.div>

          {/* Quick Search Bar */}
          <motion.form
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            onSubmit={handleHeroSearch}
            className="flex items-center max-w-2xl bg-white/10 backdrop-blur-md border border-white/20 rounded-xl p-1.5 shadow-xl"
          >
            <Search className="w-5 h-5 text-slate-300 ml-3.5 shrink-0" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={
                isMarathi
                  ? 'कोणताही शासन निर्णय, विषय किंवा प्रश्न टाइप करा...'
                  : 'Search any Government Resolution, Policy Scheme, or Ask AI...'
              }
              className="w-full bg-transparent px-3 py-2.5 text-sm text-white placeholder-slate-400 focus:outline-none"
            />
            <button
              type="submit"
              className="px-5 py-2.5 rounded-lg bg-orange-600 hover:bg-orange-500 text-white font-medium text-xs md:text-sm shrink-0 transition-colors shadow-md flex items-center space-x-1.5"
            >
              <span>{isMarathi ? 'शोधा' : 'Search AI'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </motion.form>

          {/* Quick Action Buttons */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
            className="flex flex-wrap items-center gap-3 pt-2"
          >
            <button
              onClick={() => navigate('/draft-gr')}
              className="inline-flex items-center space-x-2 px-5 py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-sm shadow-lg shadow-blue-600/30 transition-all hover:scale-105"
            >
              <FileEdit className="w-4 h-4" />
              <span>{isMarathi ? 'मसुदा तयार करा' : 'Draft GR'}</span>
            </button>

            <button
              onClick={() => navigate('/upload-gr')}
              className="inline-flex items-center space-x-2 px-5 py-3 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-semibold text-sm border border-slate-700 shadow-lg transition-all hover:scale-105"
            >
              <UploadCloud className="w-4 h-4 text-orange-400" />
              <span>{isMarathi ? 'जीआर अपलोड करा' : 'Upload GR'}</span>
            </button>

            <button
              onClick={() => navigate('/ai-assistant')}
              className="inline-flex items-center space-x-2 px-5 py-3 rounded-xl bg-white/15 hover:bg-white/25 text-white font-semibold text-sm backdrop-blur-md border border-white/20 shadow-lg transition-all hover:scale-105"
            >
              <Bot className="w-4 h-4 text-amber-300" />
              <span>{isMarathi ? 'एआय सहाय्यक' : 'AI Assistant'}</span>
            </button>
          </motion.div>
        </div>
      </div>

      {/* Statistics Cards */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-800 flex items-center space-x-2">
            <TrendingUp className="w-5 h-5 text-blue-700" />
            <span>{isMarathi ? 'प्रणाली सांख्यिकी' : 'Platform Overview'}</span>
          </h2>
          <span className="text-xs text-slate-500 font-mono">Live Data Sync</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {statCards.map((card, idx) => {
            const Icon = card.icon;
            return (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: idx * 0.1 }}
                whileHover={{ y: -4 }}
                className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm hover:shadow-md transition-all relative overflow-hidden"
              >
                <div className="flex items-start justify-between">
                  <div className="space-y-1">
                    <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                      {card.title}
                    </p>
                    <h3 className="text-3xl font-extrabold text-slate-900">{card.value}</h3>
                  </div>
                  <div className={`w-11 h-11 rounded-xl bg-gradient-to-br ${card.color} text-white flex items-center justify-center shadow-md`}>
                    <Icon className="w-6 h-6" />
                  </div>
                </div>
                <p className="text-xs text-slate-500 mt-3 flex items-center space-x-1">
                  <CheckCircle className="w-3.5 h-3.5 text-emerald-500" />
                  <span>{card.subtitle}</span>
                </p>
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* Highlights & Features Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-gradient-to-br from-slate-900 to-slate-950 text-white rounded-2xl p-6 shadow-xl border border-slate-800 flex flex-col justify-between">
          <div className="space-y-4">
            <div className="inline-flex items-center space-x-2 text-xs font-semibold text-amber-400 bg-amber-400/10 px-3 py-1 rounded-full border border-amber-400/20">
              <ShieldAlert className="w-4 h-4" />
              <span>Automated Conflict Engine</span>
            </div>
            <h3 className="text-2xl font-bold text-slate-100">
              Zero Policy Contradiction Guarantee
            </h3>
            <p className="text-slate-300 text-sm leading-relaxed">
              Every draft and uploaded resolution is automatically cross-referenced against historical Maharashtra Government Resolutions stored in ChromaDB using Gemini 3.6 Flash.
            </p>
          </div>
          <div className="pt-6 flex items-center justify-between text-xs text-slate-400 border-t border-slate-800">
            <span>RAG Retrieval • Devanagari Unicode Engine</span>
            <button
              onClick={() => navigate('/services')}
              className="text-orange-400 hover:text-orange-300 font-semibold flex items-center space-x-1"
            >
              <span>Explore Capabilities</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
          <h3 className="font-bold text-slate-800 text-base">Quick Access Links</h3>
          <div className="space-y-2.5">
            <button
              onClick={() => navigate('/government-grs')}
              className="w-full text-left p-3 rounded-xl bg-slate-50 hover:bg-slate-100 border border-slate-200 transition-colors flex items-center justify-between text-xs font-semibold text-slate-700"
            >
              <div className="flex items-center space-x-3">
                <Building2 className="w-4 h-4 text-blue-700" />
                <span>Browse Departments & GRs</span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400" />
            </button>

            <button
              onClick={() => navigate('/draft-gr')}
              className="w-full text-left p-3 rounded-xl bg-slate-50 hover:bg-slate-100 border border-slate-200 transition-colors flex items-center justify-between text-xs font-semibold text-slate-700"
            >
              <div className="flex items-center space-x-3">
                <FileEdit className="w-4 h-4 text-orange-600" />
                <span>Gazette Form Drafting</span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400" />
            </button>

            <button
              onClick={() => navigate('/ai-assistant')}
              className="w-full text-left p-3 rounded-xl bg-slate-50 hover:bg-slate-100 border border-slate-200 transition-colors flex items-center justify-between text-xs font-semibold text-slate-700"
            >
              <div className="flex items-center space-x-3">
                <Bot className="w-4 h-4 text-purple-600" />
                <span>ChatGPT-Style Querying</span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-400" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
