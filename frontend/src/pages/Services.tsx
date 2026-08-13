import React from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import {
  Bot,
  FileEdit,
  ShieldAlert,
  ScanText,
  Search,
  FileCheck2,
  ArrowRight,
  Sparkles,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

export const Services: React.FC = () => {
  const { isMarathi } = useLanguage();
  const navigate = useNavigate();

  const servicesList = [
    {
      title: isMarathi ? 'एआय शासन निर्णय सहाय्यक' : 'AI Assistant (RAG Query)',
      description: isMarathi
        ? 'लाइव्ह शासन निर्णय संदर्भ आणि कलमांसह प्रश्नांची उत्तरे मिळवा.'
        : 'Conversational assistant backed by live Maharashtra GR citations and chunk retrieval.',
      icon: Bot,
      color: 'from-blue-600 to-indigo-700',
      actionText: isMarathi ? 'सहाय्यक वापरा' : 'Launch Assistant',
      link: '/ai-assistant',
    },
    {
      title: isMarathi ? 'शासन निर्णय मसुदा जनरेटर' : 'Draft Generation',
      description: isMarathi
        ? 'अधिकृत महाराष्ट्र शासन राजपत्राच्या स्वरूपात ६-टप्प्यांचा मसुदा तयार करा.'
        : '6-step official Gazette format drafting system matching Government schema.',
      icon: FileEdit,
      color: 'from-amber-600 to-orange-700',
      actionText: isMarathi ? 'मसुदा तयार करा' : 'Create Draft',
      link: '/draft-gr',
    },
    {
      title: isMarathi ? 'धोरण परस्परविरोधी तपासणी' : 'Conflict Detection Engine',
      description: isMarathi
        ? 'नवीन मसुद्यांमधील नियम व अटींची जुन्या शासन निर्णयांसोबत स्वयंचलित तुलना.'
        : 'Cross-checks proposed clauses against historical GRs to flag contradictions.',
      icon: ShieldAlert,
      color: 'from-rose-600 to-red-800',
      actionText: isMarathi ? 'तपासणी करा' : 'Scan Documents',
      link: '/upload-gr',
    },
    {
      title: isMarathi ? 'ओसीआर व दस्तऐवज प्रक्रिया' : 'OCR & Metadata Extraction',
      description: isMarathi
        ? 'स्कॅन केलेल्या पीडीएफ दस्तऐवजांमधून मजकूर व माहिती एक्सट्रॅक्ट करा.'
        : 'Extracts Marathi & English text, GR numbers, and metadata from uploaded PDFs.',
      icon: ScanText,
      color: 'from-emerald-600 to-teal-800',
      actionText: isMarathi ? 'दस्तऐवज अपलोड करा' : 'Upload GR',
      link: '/upload-gr',
    },
    {
      title: isMarathi ? 'शासन निर्णय शोध प्रणाली' : 'Government Resolution Search',
      description: isMarathi
        ? 'विभागनिहाय, वर्षनिहाय आणि विषयनिहाय शासन निर्णय त्वरित शोधा.'
        : 'Filter and search resolutions across all 14+ Administrative Departments.',
      icon: Search,
      color: 'from-purple-600 to-indigo-800',
      actionText: isMarathi ? 'जीआर शोधा' : 'Search GRs',
      link: '/government-grs',
    },
    {
      title: isMarathi ? 'देवनागरी पीडीएफ जनरेशन' : 'PDF Processing & HarfBuzz Engine',
      description: isMarathi
        ? 'मराठी जोडाक्षरे व अक्षरांच्या योग्य मांडणीसह शासकीय पीडीएफ जनरेशन.'
        : 'Playwright Chromium + HarfBuzz shaping engine for accurate Marathi typography.',
      icon: FileCheck2,
      color: 'from-cyan-600 to-blue-800',
      actionText: isMarathi ? 'अधिक माहिती' : 'Explore Engine',
      link: '/draft-gr',
    },
  ];

  return (
    <div className="space-y-8 pb-12">
      {/* Header */}
      <div className="border-b border-slate-200 pb-4">
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center space-x-3">
          <Sparkles className="w-8 h-8 text-blue-700" />
          <span>{isMarathi ? 'प्रणाली सेवा व सुविधा' : 'Platform Services & Capabilities'}</span>
        </h1>
        <p className="text-slate-500 text-xs md:text-sm mt-1">
          {isMarathi
            ? 'महाराष्ट्र शासन निर्णय पोर्टलद्वारे उपलब्ध असलेल्या मुख्य सुविधांची माहिती.'
            : 'Core AI capabilities supporting Maharashtra Government Resolution processing.'}
        </p>
      </div>

      {/* Services Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {servicesList.map((service, idx) => {
          const Icon = service.icon;
          return (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3, delay: idx * 0.05 }}
              whileHover={{ y: -4 }}
              className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm hover:shadow-xl transition-all flex flex-col justify-between group"
            >
              <div className="space-y-4">
                <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${service.color} text-white flex items-center justify-center shadow-md`}>
                  <Icon className="w-6 h-6" />
                </div>

                <div>
                  <h3 className="text-lg font-bold text-slate-900 group-hover:text-blue-700 transition-colors">
                    {service.title}
                  </h3>
                  <p className="text-xs text-slate-600 mt-2 leading-relaxed">
                    {service.description}
                  </p>
                </div>
              </div>

              <div className="pt-6 border-t border-slate-100 flex items-center justify-between">
                <span className="text-[11px] font-bold text-emerald-600 uppercase tracking-wider">
                  Active Operational
                </span>
                <button
                  onClick={() => navigate(service.link)}
                  className="inline-flex items-center space-x-1.5 text-xs font-bold text-blue-700 hover:text-blue-800 transition-colors group-hover:translate-x-0.5"
                >
                  <span>{service.actionText}</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};
