import React, { useState, useEffect, useRef } from 'react';
import { useSearchParams } from 'react-router-dom';
import { motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import {
  Bot,
  User,
  Send,
  Sparkles,
  FileText,
  Eye,
  Copy,
  Check,
  RotateCcw,
  BookOpen,
} from 'lucide-react';
import { PDFViewerModal } from '../components/common/PDFViewerModal';
import { useLanguage } from '../context/LanguageContext';
import { apiService } from '../api/services';
import type { Citation } from '../api/types';

interface Message {
  id: string;
  sender: 'user' | 'assistant';
  text: string;
  timestamp: string;
  citations?: Citation[];
  supportingClauses?: string[];
  summary?: string | null;
  draftData?: Record<string, any>;
  isStreaming?: boolean;
}

export const AIAssistant: React.FC = () => {
  const { isMarathi } = useLanguage();
  const [searchParams] = useSearchParams();
  const initialQuery = searchParams.get('query') || '';

  const [inputQuery, setInputQuery] = useState(initialQuery);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'welcome_1',
      sender: 'assistant',
      text: isMarathi
        ? 'नमस्कार! मी महाराष्ट्र शासन निर्णय एआय सहाय्यक आहे. मी तुम्हाला शासन निर्णय शोधणे, तुलना करणे, विश्लेषण करणे आणि मसुदा तयार करण्यात मदत करू शकतो. आज मी तुम्हाला कशी मदत करू?'
        : 'Welcome to the Maharashtra Government Resolution AI Assistant. I can help you search, compare, analyze, and draft official Government Resolutions backed by live document citations. How may I assist you today?',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [activeCitations, setActiveCitations] = useState<Citation[]>([]);
  const [activeSupportingClauses, setActiveSupportingClauses] = useState<string[]>([]);

  // PDF Viewer Modal
  const [activePdfUrl, setActivePdfUrl] = useState<string | null>(null);
  const [pdfTitle, setPdfTitle] = useState('');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const processedQueryRef = useRef<string | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  // Handle query parameter passed from other pages (Dashboard / GR cards) exactly once
  useEffect(() => {
    if (initialQuery && processedQueryRef.current !== initialQuery) {
      processedQueryRef.current = initialQuery;
      handleSendMessage(initialQuery);
    }
  }, [initialQuery]);

  const handleSendMessage = async (queryText?: string) => {
    const textToSend = queryText || inputQuery;
    if (!textToSend.trim() || loading) return;

    const userMessageId = `msg_user_${Date.now()}`;
    const userMsg: Message = {
      id: userMessageId,
      sender: 'user',
      text: textToSend.trim(),
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!queryText) setInputQuery('');
    setLoading(true);

    try {
      const response = await apiService.generateAnswer({
        query: textToSend.trim(),
        language: isMarathi ? 'Marathi' : 'English',
      });

      const assistantMsg: Message = {
        id: `msg_assistant_${Date.now()}`,
        sender: 'assistant',
        text: response.response || 'Response generated successfully.',
        citations: response.citations || [],
        supportingClauses: response.supporting_clauses || [],
        summary: response.summary,
        draftData: response.draft,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };

      setMessages((prev) => [...prev, assistantMsg]);
      if (response.citations && response.citations.length > 0) {
        setActiveCitations(response.citations);
      }
      if (response.supporting_clauses) {
        setActiveSupportingClauses(response.supporting_clauses);
      }
    } catch (error) {
      console.error('Error generating answer:', error);
      const errorMsg: Message = {
        id: `msg_err_${Date.now()}`,
        sender: 'assistant',
        text: 'Sorry, an error occurred while connecting to the AI Assistant backend. Please verify that the FastAPI backend server is running.',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyMessage = (id: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleRegenerate = () => {
    const lastUserMsg = [...messages].reverse().find((m) => m.sender === 'user');
    if (lastUserMsg) {
      handleSendMessage(lastUserMsg.text);
    }
  };

  return (
    <div className="h-[calc(100vh-6.5rem)] flex flex-col lg:flex-row gap-6 overflow-hidden">
      {/* Left Chat Conversation Panel */}
      <div className="flex-1 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden">
        {/* Chat Header */}
        <div className="px-6 py-4 border-b border-slate-200 bg-slate-900 text-white flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-orange-500/20 border border-orange-500/30 flex items-center justify-center text-orange-400">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h2 className="font-bold text-base text-slate-100 flex items-center space-x-2">
                <span>MAHA-GR AI Copilot</span>
                <span className="px-2 py-0.5 rounded-md text-[10px] bg-blue-600 text-white font-mono font-bold">
                  Gemini 3.6 Flash
                </span>
              </h2>
              <p className="text-xs text-slate-400">
                {isMarathi
                  ? 'महाराष्ट्र शासन निर्णय डेटाबेसद्वारे प्रमाणित उत्तरे'
                  : 'Live RAG Querying over Maharashtra GR Database'}
              </p>
            </div>
          </div>

          <button
            onClick={handleRegenerate}
            disabled={loading || messages.length <= 1}
            className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white transition-colors text-xs font-medium flex items-center space-x-1.5 disabled:opacity-50"
            title="Regenerate Last Response"
          >
            <RotateCcw className="w-4 h-4" />
            <span className="hidden sm:inline">Regenerate</span>
          </button>
        </div>

        {/* Message History */}
        <div className="flex-1 p-4 md:p-6 overflow-y-auto space-y-6">
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex space-x-3.5 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.sender === 'assistant' && (
                <div className="w-8 h-8 rounded-xl bg-blue-900 text-amber-400 flex items-center justify-center font-bold text-xs shrink-0 shadow-md">
                  <Bot className="w-4 h-4" />
                </div>
              )}

              <div className={`max-w-2xl space-y-2 ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}>
                <div
                  className={`p-4 rounded-2xl shadow-xs text-sm leading-relaxed ${
                    msg.sender === 'user'
                      ? 'bg-blue-600 text-white rounded-br-none font-medium'
                      : 'bg-slate-50 border border-slate-200/90 text-slate-900 rounded-bl-none'
                  }`}
                >
                  {msg.sender === 'assistant' ? (
                    <div className="prose prose-sm max-w-none text-slate-800 font-sans">
                      <ReactMarkdown>{msg.text}</ReactMarkdown>
                    </div>
                  ) : (
                    <p className="whitespace-pre-wrap">{msg.text}</p>
                  )}

                  {/* Summary Box if present */}
                  {msg.summary && (
                    <div className="mt-3 p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-950 space-y-1">
                      <div className="font-bold flex items-center space-x-1.5 text-amber-900">
                        <Sparkles className="w-3.5 h-3.5 text-amber-600" />
                        <span>Executive Summary:</span>
                      </div>
                      <p className="italic leading-relaxed">{msg.summary}</p>
                    </div>
                  )}

                  {/* Embedded Inline Citations preview */}
                  {msg.citations && msg.citations.length > 0 && (
                    <div className="mt-4 pt-3 border-t border-slate-200/80 space-y-2">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 flex items-center space-x-1">
                        <BookOpen className="w-3.5 h-3.5 text-blue-700" />
                        <span>Citations & References ({msg.citations.length})</span>
                      </span>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        {msg.citations.map((cite, cIdx) => (
                          <button
                            key={cIdx}
                            onClick={() => {
                              setActivePdfUrl(cite.pdf_url);
                              setPdfTitle(`${cite.document} (${cite.department})`);
                            }}
                            className="text-left p-2 rounded-lg bg-white hover:bg-blue-50 border border-slate-200 hover:border-blue-300 transition-colors flex items-center justify-between text-xs group shadow-2xs"
                          >
                            <div className="truncate pr-2">
                              <span className="font-bold text-slate-800 block truncate">{cite.document}</span>
                              <span className="text-[10px] text-slate-500">{cite.department}</span>
                            </div>
                            <Eye className="w-3.5 h-3.5 text-blue-600 shrink-0 opacity-70 group-hover:opacity-100" />
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {/* Message Timestamp & Actions */}
                <div className={`flex items-center space-x-2 text-[10px] text-slate-400 px-1 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <span>{msg.timestamp}</span>
                  <button
                    onClick={() => handleCopyMessage(msg.id, msg.text)}
                    className="hover:text-slate-600 flex items-center space-x-0.5"
                    title="Copy text"
                  >
                    {copiedId === msg.id ? (
                      <Check className="w-3 h-3 text-emerald-600" />
                    ) : (
                      <Copy className="w-3 h-3" />
                    )}
                  </button>
                </div>
              </div>

              {msg.sender === 'user' && (
                <div className="w-8 h-8 rounded-xl bg-orange-600 text-white flex items-center justify-center font-bold text-xs shrink-0 shadow-md">
                  <User className="w-4 h-4" />
                </div>
              )}
            </motion.div>
          ))}

          {/* Loading Animation */}
          {loading && (
            <div className="flex space-x-3 items-start animate-in fade-in">
              <div className="w-8 h-8 rounded-xl bg-blue-900 text-amber-400 flex items-center justify-center font-bold text-xs shrink-0 shadow-md">
                <Bot className="w-4 h-4" />
              </div>
              <div className="bg-slate-100 border border-slate-200 p-4 rounded-2xl rounded-bl-none text-xs text-slate-600 flex items-center space-x-3">
                <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                <span>Scanning ChromaDB and generating response with Gemini 3.6 Flash...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Bar */}
        <div className="p-4 bg-slate-50 border-t border-slate-200">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSendMessage();
            }}
            className="flex items-center space-x-2 bg-white rounded-xl p-2 border border-slate-300 focus-within:border-blue-600 focus-within:ring-2 focus-within:ring-blue-600/20 shadow-sm"
          >
            <input
              type="text"
              value={inputQuery}
              onChange={(e) => setInputQuery(e.target.value)}
              disabled={loading}
              placeholder={
                isMarathi
                  ? 'महाराष्ट्र शासन निर्णयांबाबत प्रश्न विचारा (उदा: AI संशोधन केंद्र अनुदान)...'
                  : 'Ask about any Maharashtra Government Resolution (e.g. laptop distribution policy)...'
              }
              className="flex-1 bg-transparent px-3 py-2 text-xs md:text-sm text-slate-900 placeholder-slate-400 focus:outline-none"
            />

            <button
              type="submit"
              disabled={!inputQuery.trim() || loading}
              className="px-4 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs md:text-sm transition-all disabled:opacity-50 flex items-center space-x-1.5 shadow-md"
            >
              <span>Send</span>
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>
      </div>

      {/* Right Smart References Panel */}
      <div className="w-full lg:w-96 bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col overflow-hidden">
        {/* Panel Header */}
        <div className="px-5 py-4 border-b border-slate-200 bg-slate-950 text-white flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <BookOpen className="w-5 h-5 text-orange-400" />
            <h3 className="font-bold text-sm text-slate-100">Smart References</h3>
          </div>
          <span className="px-2 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300 font-mono font-bold">
            {activeCitations.length} Cited
          </span>
        </div>

        {/* References List */}
        <div className="flex-1 p-4 overflow-y-auto space-y-4">
          {activeCitations.length === 0 ? (
            <div className="py-12 text-center text-slate-400 space-y-3">
              <FileText className="w-10 h-10 mx-auto text-slate-300" />
              <p className="text-xs">No active citations yet.</p>
              <p className="text-[11px] text-slate-400 px-4">
                Ask a question in the AI Assistant to automatically pull live GR references & clauses.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                Active Grounded Sources
              </span>

              {activeCitations.map((cite, idx) => (
                <motion.div
                  key={idx}
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: idx * 0.1 }}
                  className="bg-slate-50 border border-slate-200 hover:border-blue-300 rounded-xl p-3.5 space-y-2.5 transition-all shadow-2xs hover:shadow-xs group"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-blue-100 text-blue-900 border border-blue-200">
                        Chunk #{cite.chunk_number || '1'}
                      </span>
                      <h4 className="font-bold text-xs text-slate-900 mt-1.5 group-hover:text-blue-700 transition-colors line-clamp-1">
                        {cite.document}
                      </h4>
                    </div>
                  </div>

                  <div className="text-[11px] text-slate-600 space-y-0.5">
                    <p><strong>Department:</strong> {cite.department}</p>
                    <p><strong>Gazette Date:</strong> {cite.date}</p>
                  </div>

                  {/* Action Button: Opens embedded PDF viewer */}
                  <button
                    onClick={() => {
                      setActivePdfUrl(cite.pdf_url);
                      setPdfTitle(`${cite.document} — ${cite.department}`);
                    }}
                    className="w-full mt-2 py-1.5 px-3 rounded-lg bg-white hover:bg-blue-600 text-slate-700 hover:text-white text-xs font-semibold border border-slate-200 hover:border-blue-600 transition-all flex items-center justify-center space-x-1.5 shadow-2xs"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>View Embedded PDF</span>
                  </button>
                </motion.div>
              ))}

              {/* Supporting Clauses Section if present */}
              {activeSupportingClauses.length > 0 && (
                <div className="pt-4 border-t border-slate-200 space-y-3">
                  <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">
                    Extracted Clauses
                  </span>
                  <div className="bg-amber-50/70 border border-amber-200 rounded-xl p-3 text-xs text-amber-950 space-y-1">
                    <ul className="list-disc list-inside text-[11px] text-amber-800 space-y-1 pl-1">
                      {activeSupportingClauses.map((clause, cIdx) => (
                        <li key={cIdx}>{clause}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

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
