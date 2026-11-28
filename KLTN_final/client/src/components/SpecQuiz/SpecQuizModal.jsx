import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { X, ChevronRight, BrainCircuit, Monitor, Wallet, Cpu } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const QUESTIONS = [
  {
    id: 'need',
    title: 'Nhu cầu chính của bạn là gì?',
    icon: Monitor,
    options: [
      { label: 'Văn phòng & Học tập', value: 'office' },
      { label: 'Chơi game (Gaming)', value: 'gaming' },
      { label: 'Đồ họa & Kỹ thuật', value: 'graphic' }
    ]
  },
  {
    id: 'budget',
    title: 'Ngân sách dự kiến?',
    icon: Wallet,
    options: [
      { label: 'Dưới 15 triệu', value: 'low' },
      { label: '15 - 25 triệu', value: 'medium' },
      { label: 'Trên 25 triệu', value: 'high' }
    ]
  },
  {
    id: 'brand',
    title: 'Thương hiệu yêu thích?',
    icon: Cpu,
    options: [
      { label: 'Dell / HP', value: 'dell_hp' },
      { label: 'ASUS / Acer', value: 'asus_acer' },
      { label: 'MacBook', value: 'apple' },
      { label: 'Không quan trọng', value: 'any' }
    ]
  }
];

export default function SpecQuizModal({ isOpen, onClose }) {
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState({});
  const navigate = useNavigate();

  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    document.body.style.overflow = 'hidden';

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = 'unset';
    };
  }, [isOpen, onClose]);

  const handleSelect = (val) => {
    const finalAnswers = { ...answers, [QUESTIONS[step].id]: val };
    setAnswers(finalAnswers);
    if (step < QUESTIONS.length - 1) {
      setStep(s => s + 1);
    } else {
      // Done, navigate to products with active category & search filters
      onClose();
      const params = new URLSearchParams({ category: 'laptop' });
      if (finalAnswers.need === 'gaming') params.set('search', 'RTX');
      else if (finalAnswers.brand === 'apple') params.set('search', 'MacBook');
      navigate(`/products?${params.toString()}`, { state: { quizResults: finalAnswers } });
      setStep(0);
      setAnswers({});
    }
  };

  if (!isOpen) return null;

  const currentQ = QUESTIONS[step];
  const Icon = currentQ.icon;

  const modalContent = (
    <AnimatePresence>
      <div className="fixed inset-0 z-[99999] flex items-center justify-center p-4">
        {/* Backdrop */}
        <motion.div 
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-black/60 backdrop-blur-sm"
          onClick={onClose}
        />

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: 20 }}
          className="relative w-full max-w-lg rounded-3xl bg-white dark:bg-slate-800 p-6 shadow-2xl z-10 border border-transparent dark:border-slate-700"
          onClick={(e) => e.stopPropagation()}
        >
          <button
            onClick={onClose}
            className="absolute right-4 top-4 rounded-full p-2 text-ink-muted dark:text-slate-400 hover:bg-surface-100 dark:hover:bg-slate-700 hover:text-ink dark:hover:text-white transition-colors"
          >
            <X className="h-5 w-5" />
          </button>

          <div className="mb-6 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 dark:bg-brand-900/40 text-brand dark:text-brand-300">
              <BrainCircuit className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-ink dark:text-white">Gợi ý máy tự động</h2>
              <p className="text-xs text-ink-muted dark:text-slate-400">Trả lời 3 câu hỏi để tìm máy phù hợp</p>
            </div>
          </div>

          <div className="mb-6 flex gap-2">
            {QUESTIONS.map((q, i) => (
              <div key={q.id} className={`h-1.5 flex-1 rounded-full ${i <= step ? 'bg-brand' : 'bg-surface-200 dark:bg-slate-700'}`} />
            ))}
          </div>

          <div className="space-y-4">
            <h3 className="text-lg font-bold text-ink dark:text-white flex items-center gap-2">
              <Icon className="h-5 w-5 text-brand" /> {currentQ.title}
            </h3>
            <div className="grid gap-3">
              {currentQ.options.map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => handleSelect(opt.value)}
                  className="flex w-full items-center justify-between rounded-xl border border-surface-200 dark:border-slate-700 p-4 text-left hover:border-brand dark:hover:border-brand-500 hover:bg-brand-50 dark:hover:bg-slate-750 hover:text-brand dark:hover:text-brand-300 dark:text-slate-200 transition-all"
                >
                  <span className="font-medium">{opt.label}</span>
                  <ChevronRight className="h-4 w-4" />
                </button>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );

  return createPortal(modalContent, document.body);
}
