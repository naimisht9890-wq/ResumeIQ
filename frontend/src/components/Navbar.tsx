"use client";

import React from "react";
import { Sparkles, ShieldCheck, UserCheck } from "lucide-react";

interface Props {
  activeTab: string;
  onTabChange: (tab: string) => void;
  hasResume: boolean;
  userEmail?: string;
  onSignOut?: () => void;
  onDeleteAccount?: () => void;
}

export const Navbar: React.FC<Props> = ({
  activeTab,
  onTabChange,
  hasResume,
  userEmail,
  onSignOut,
  onDeleteAccount,
}) => {
  const navItems = [
    { id: "upload", label: "Upload & Match" },
    { id: "score", label: "ATS Score", disabled: !hasResume },
    { id: "analysis", label: "Strengths & Weaknesses", disabled: !hasResume },
    { id: "tailor", label: "Tailor Resume", disabled: !hasResume },
    { id: "cover-letter", label: "Cover Letter", disabled: !hasResume },
    { id: "documents", label: "Documents & Export", disabled: !hasResume },
  ];

  return (
    <header className="border-b border-slate-800/80 bg-slate-950/70 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-3 cursor-pointer" onClick={() => onTabChange("upload")}>
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-blue-600 via-indigo-500 to-emerald-400 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <span className="text-lg font-bold text-white tracking-tight">
              Resume<span className="text-blue-400">IQ</span>
            </span>
            <span className="hidden sm:inline-block ml-2 text-[10px] font-bold uppercase tracking-wider bg-blue-950/70 text-blue-400 border border-blue-800/60 px-2 py-0.5 rounded-full">
              RAG + GenAI
            </span>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="hidden md:flex items-center gap-1 bg-slate-900/80 border border-slate-800/90 p-1 rounded-xl">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => onTabChange(item.id)}
              disabled={item.disabled}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
                activeTab === item.id
                  ? "bg-blue-600 text-white font-semibold shadow-md shadow-blue-900/30"
                  : item.disabled
                  ? "text-slate-600 cursor-not-allowed"
                  : "text-slate-400 hover:text-slate-200 hover:bg-slate-850"
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        {/* User Account / Status */}
        <div className="flex items-center gap-3">
          {userEmail ? (
            <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-xl text-xs text-slate-300">
              <UserCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span className="hidden sm:inline font-mono">{userEmail}</span>
              {onSignOut && (
                <button
                  onClick={onSignOut}
                  className="ml-2 text-slate-500 hover:text-slate-300 transition text-[11px] underline"
                >
                  Sign Out
                </button>
              )}
              {onDeleteAccount && (
                <button
                  onClick={onDeleteAccount}
                  className="ml-1 text-rose-400 hover:text-rose-300 transition text-[11px] underline"
                >
                  Delete Account
                </button>
              )}
            </div>
          ) : (
            <div className="text-xs text-slate-400 flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5 text-blue-400" />
              <span>Session Active</span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
