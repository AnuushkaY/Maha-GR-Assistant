import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Building2,
  FileText,
  Search,
  Filter,
  Calendar,
  Eye,
  Bot,
  Sparkles,
  ArrowLeft,
  ChevronRight,
  BookOpen,
} from 'lucide-react';
import { PDFViewerModal } from '../components/common/PDFViewerModal';
import { useLanguage } from '../context/LanguageContext';
import { apiService } from '../api/services';

interface GRRecord {
  gr_id: string;
  subject: string;
  department: string;
  gr_ref_number: string;
  date: string;
  pdf_url: string;
  summary?: string;
  status: string;
}

interface Department {
  id: string;
  name: string;
  marathiName: string;
  icon: any;
  count: number;
  latestDate: string;
  color: string;
}

export const GovernmentGRs: React.FC = () => {
  const { isMarathi } = useLanguage();
  const navigate = useNavigate();

  const [selectedDept, setSelectedDept] = useState<Department | null>(null);
  const [grs, setGrs] = useState<GRRecord[]>([]);
  const [loading, setLoading] = useState(false);

  // Search & Filter state
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedYear, setSelectedYear] = useState('ALL');
  const [activePdfUrl, setActivePdfUrl] = useState<string | null>(null);
  const [pdfTitle, setPdfTitle] = useState('');

  const [departments, setDepartments] = useState<Department[]>([
    {
      id: 'Electronics, Information Technology and Artificial Intelligence',
      name: 'Electronics, IT & Artificial Intelligence',
      marathiName: 'इलेक्ट्रॉनिक्स, माहिती तंत्रज्ञान व कृत्रिम बुद्धिमत्ता विभाग',
      icon: Building2,
      count: 0,
      latestDate: 'N/A',
      color: 'from-blue-600 to-indigo-700',
    },
    {
      id: 'Skill Development, Employment, Entrepreneurship and Innovation',
      name: 'Skill Development, Employment & Innovation',
      marathiName: 'कौशल्य, रोजगार, उद्योजकता व नाविन्यता विभाग',
      icon: BookOpen,
      count: 0,
      latestDate: 'N/A',
      color: 'from-amber-600 to-orange-700',
    },
    {
      id: 'Higher and Technical Education',
      name: 'Higher & Technical Education Department',
      marathiName: 'उच्च व तंत्र शिक्षण विभाग',
      icon: Building2,
      count: 0,
      latestDate: 'N/A',
      color: 'from-indigo-600 to-purple-700',
    },
    {
      id: 'Energy',
      name: 'Energy Department',
      marathiName: 'ऊर्जा विभाग',
      icon: Building2,
      count: 0,
      latestDate: 'N/A',
      color: 'from-emerald-600 to-teal-800',
    },
    {
      id: 'Agriculture',
      name: 'Agriculture Department',
      marathiName: 'कृषि विभाग',
      icon: Building2,
      count: 0,
      latestDate: 'N/A',
      color: 'from-green-600 to-emerald-800',
    },
    {
      id: 'Law and Judiciary',
      name: 'Law & Judiciary Department',
      marathiName: 'विधी व न्याय विभाग',
      icon: Building2,
      count: 0,
      latestDate: 'N/A',
      color: 'from-rose-600 to-red-800',
    },
  ]);

  // Dynamically fetch actual department counts & latest dates from backend
  useEffect(() => {
    const fetchDeptStats = async () => {
      try {
        const backendDepts = await apiService.getDepartments();
        if (Array.isArray(backendDepts)) {
          setDepartments((prevDepts) =>
            prevDepts.map((d) => {
              const matched = backendDepts.find(
                (bd: any) =>
                  bd.id?.toLowerCase().includes(d.id.toLowerCase()) ||
                  d.id.toLowerCase().includes(bd.id?.toLowerCase())
              );
              return matched
                ? { ...d, count: matched.count || 0, latestDate: matched.latestDate || 'N/A' }
                : d;
            })
          );
        }
      } catch (err) {
        console.error('Failed to fetch dynamic department stats:', err);
      }
    };
    fetchDeptStats();
  }, []);

  // Fetch GRs strictly filtered by department when a department is selected
  useEffect(() => {
    if (selectedDept) {
      fetchDepartmentGRs(selectedDept.id);
    }
  }, [selectedDept]);

  const fetchDepartmentGRs = async (deptName: string) => {
    setLoading(true);
    try {
      const response = await apiService.getGRsByDepartment(deptName);
      const fetchedGrs = response.grs || [];
      const records: GRRecord[] = fetchedGrs.map((g: any, idx: number) => ({
        gr_id: g.gr_id || `GR_${idx + 1}`,
        subject: g.subject,
        department: g.department || deptName,
        gr_ref_number: g.gr_ref_number || (g.document ? g.document.split('.')[0] : 'GR-2026'),
        date: g.date || '2026-08-01',
        pdf_url: g.pdf_url,
        summary: g.summary || 'Official Government Resolution document.',
        status: g.status || 'ACTIVE',
      }));

      setGrs(records);
    } catch (error) {
      console.error('Error fetching department GRs:', error);
      setGrs([]);
    } finally {
      setLoading(false);
    }
  };

  // Filter GRs
  const filteredGrs = grs.filter((gr) => {
    const matchesSearch =
      gr.subject.toLowerCase().includes(searchTerm.toLowerCase()) ||
      gr.gr_ref_number.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesYear = selectedYear === 'ALL' || gr.date.includes(selectedYear);
    return matchesSearch && matchesYear;
  });

  const handleAskAI = (gr: GRRecord) => {
    navigate(`/ai-assistant?query=${encodeURIComponent(`Explain details of ${gr.gr_ref_number} ${gr.subject}`)}`);
  };

  return (
    <div className="space-y-6 pb-8">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-slate-900 tracking-tight flex items-center space-x-3">
            <Building2 className="w-8 h-8 text-blue-700" />
            <span>{isMarathi ? 'शासकीय विभाग व शासन निर्णय' : 'Government Departments & GRs'}</span>
          </h1>
          <p className="text-slate-500 text-xs md:text-sm mt-1">
            {isMarathi
              ? 'विभागानुसार शासन निर्णय शोधा, पहा व एआय द्वारे विश्लेषण करा.'
              : 'Browse Official Maharashtra Government Resolutions by Department.'}
          </p>
        </div>

        {selectedDept && (
          <button
            onClick={() => setSelectedDept(null)}
            className="inline-flex items-center space-x-2 px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition-colors self-start md:self-auto"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>{isMarathi ? 'सर्व विभाग पहा' : 'Back to Departments'}</span>
          </button>
        )}
      </div>

      {/* Main Content Area */}
      {!selectedDept ? (
        /* Department Grid View */
        <div className="space-y-4">
          <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">
            {isMarathi ? 'विभाग निवडा' : 'Select Administrative Department'}
          </p>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {departments.map((dept, idx) => {
              const Icon = dept.icon;
              return (
                <motion.div
                  key={dept.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3, delay: idx * 0.05 }}
                  whileHover={{ y: -4 }}
                  onClick={() => setSelectedDept(dept)}
                  className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm hover:shadow-xl transition-all cursor-pointer group flex flex-col justify-between"
                >
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${dept.color} text-white flex items-center justify-center shadow-md`}>
                        <Icon className="w-6 h-6" />
                      </div>
                      <span className="px-2.5 py-1 rounded-full bg-blue-50 text-blue-800 border border-blue-200 text-xs font-bold">
                        {dept.count} GRs
                      </span>
                    </div>

                    <div>
                      <h3 className="text-base font-bold text-slate-900 group-hover:text-blue-700 transition-colors">
                        {isMarathi ? dept.marathiName : dept.name}
                      </h3>
                      <p className="text-xs text-slate-500 mt-1 font-mono">{dept.id}</p>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                    <div className="flex items-center space-x-1">
                      <Calendar className="w-3.5 h-3.5 text-slate-400" />
                      <span>Updated: {dept.latestDate}</span>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-blue-700 group-hover:translate-x-1 transition-all" />
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>
      ) : (
        /* Inside Selected Department View */
        <div className="space-y-6 animate-in fade-in duration-300">
          {/* Department Banner */}
          <div className="bg-slate-900 text-white rounded-2xl p-6 shadow-xl border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <span className="text-xs font-bold text-orange-400 uppercase tracking-widest">
                Selected Department
              </span>
              <h2 className="text-2xl font-black">
                {isMarathi ? selectedDept.marathiName : selectedDept.name}
              </h2>
              <p className="text-xs text-slate-300">Official Government Resolutions & Policy Documents</p>
            </div>
            <div className="flex items-center space-x-3 text-xs bg-slate-800/80 px-4 py-2 rounded-xl border border-slate-700 shrink-0">
              <FileText className="w-4 h-4 text-orange-400" />
              <span>Total Indexed: <strong>{filteredGrs.length}</strong></span>
            </div>
          </div>

          {/* Search & Filter Control Bar */}
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="relative flex-1 w-full">
              <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder={isMarathi ? 'विषय, विषय सूची किंवा जीआर नंबर शोधा...' : 'Search by Subject, GR Number, or Keywords...'}
                className="w-full pl-10 pr-4 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs md:text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-600/20 focus:border-blue-600"
              />
            </div>

            <div className="flex items-center space-x-3 w-full sm:w-auto">
              <div className="flex items-center space-x-2 text-xs text-slate-600">
                <Filter className="w-4 h-4 text-slate-400" />
                <span>Year:</span>
              </div>
              <select
                value={selectedYear}
                onChange={(e) => setSelectedYear(e.target.value)}
                className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-xs font-semibold text-slate-700 focus:outline-none"
              >
                <option value="ALL">All Years</option>
                <option value="2026">2026</option>
                <option value="2025">2025</option>
                <option value="2024">2024</option>
              </select>
            </div>
          </div>

          {/* GR Cards List */}
          {loading ? (
            <div className="py-12 text-center text-slate-500 space-y-3">
              <div className="w-8 h-8 border-3 border-blue-700 border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-xs font-medium">Fetching Government Resolutions from Backend...</p>
            </div>
          ) : filteredGrs.length === 0 ? (
            <div className="bg-white rounded-xl p-12 text-center border border-slate-200 space-y-3">
              <FileText className="w-12 h-12 text-slate-300 mx-auto" />
              <h4 className="font-bold text-slate-700 text-base">No Resolutions Found</h4>
              <p className="text-xs text-slate-500">Try adjusting your search query or year filter.</p>
            </div>
          ) : (
            <div className="space-y-4">
              {filteredGrs.map((gr) => (
                <motion.div
                  key={gr.gr_id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm hover:shadow-md transition-all space-y-4"
                >
                  <div className="flex flex-col md:flex-row md:items-start justify-between gap-3">
                    <div className="space-y-1.5 flex-1">
                      <div className="flex items-center space-x-2">
                        <span className="px-2.5 py-0.5 rounded text-[11px] font-mono font-bold bg-blue-50 text-blue-800 border border-blue-200">
                          {gr.gr_ref_number}
                        </span>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                          {gr.status}
                        </span>
                      </div>
                      <h4 className="text-base font-bold text-slate-900 leading-snug">
                        {gr.subject}
                      </h4>
                    </div>

                    <div className="flex items-center space-x-2 text-xs text-slate-500 font-medium shrink-0">
                      <Calendar className="w-4 h-4 text-slate-400" />
                      <span>{gr.date}</span>
                    </div>
                  </div>

                  {/* Card Actions */}
                  <div className="pt-2 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100">
                    <span className="text-xs text-slate-500 font-medium">
                      Department: <strong className="text-slate-800">{gr.department}</strong>
                    </span>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => {
                          setActivePdfUrl(gr.pdf_url);
                          setPdfTitle(gr.subject);
                        }}
                        className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-blue-50 hover:bg-blue-100 text-blue-800 text-xs font-semibold border border-blue-200 transition-colors"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>View PDF</span>
                      </button>

                      <button
                        onClick={() => handleAskAI(gr)}
                        className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition-colors"
                      >
                        <Bot className="w-3.5 h-3.5" />
                        <span>Ask AI</span>
                      </button>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* PDF Viewer Modal */}
      <PDFViewerModal
        isOpen={!!activePdfUrl}
        onClose={() => setActivePdfUrl(null)}
        pdfUrl={activePdfUrl}
        title={pdfTitle}
      />
    </div>
  );
};
