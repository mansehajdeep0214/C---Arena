import React from 'react'
import Editor from '@monaco-editor/react'
import { Play, Send, RotateCcw } from 'lucide-react'

export const DEFAULT_C_BOILERPLATE = `#include <stdio.h>

int main() {
    // Write your code here

    return 0;
}
`

export default function CodeEditorPane({
  code,
  onChange,
  onRun,
  onSubmit,
  running = false,
  submitting = false,
  submitLabel = 'Submit Code',
  runLabel = 'Run Code',
  readOnly = false,
  height = '100%',
}) {
  return (
    <div className="flex flex-col h-full bg-[#0d0d12] border border-[#262633] rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 bg-[#121218] border-b border-[#262633]">
        <div className="flex items-center gap-2">
          <span className="px-2 py-0.5 text-xs font-mono font-semibold rounded bg-rose-500/15 text-rose-400 border border-rose-500/30">
            C (GCC C11)
          </span>
          <span className="text-xs text-zinc-500 hidden sm:inline">Isolated Sandbox Execution</span>
        </div>
        <div className="flex items-center gap-2">
          {!readOnly && (
            <button
              type="button"
              onClick={() => onChange(DEFAULT_C_BOILERPLATE)}
              title="Reset to default boilerplate"
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-zinc-400 hover:text-white bg-[#1a1a23] hover:bg-[#23232f] border border-[#2c2c3a] rounded-lg transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset
            </button>
          )}
          {onRun && (
            <button
              type="button"
              onClick={onRun}
              disabled={running || submitting}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold text-zinc-100 bg-[#1e1e28] hover:bg-[#282836] border border-[#323244] rounded-lg transition-colors disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5 text-emerald-400" />
              {running ? 'Running...' : runLabel}
            </button>
          )}
          {onSubmit && (
            <button
              type="button"
              onClick={onSubmit}
              disabled={running || submitting}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold text-white bg-rose-600 hover:bg-rose-500 rounded-lg shadow-sm shadow-rose-900/40 transition-colors disabled:opacity-50"
            >
              <Send className="w-3.5 h-3.5" />
              {submitting ? 'Judging...' : submitLabel}
            </button>
          )}
        </div>
      </div>

      <div className="flex-1 min-h-[260px]">
        <Editor
          height={height}
          defaultLanguage="c"
          language="c"
          theme="vs-dark"
          value={code}
          onChange={(val) => onChange(val ?? '')}
          options={{
            readOnly,
            fontSize: 14,
            fontFamily: "'JetBrains Mono', 'Fira Code', Consolas, monospace",
            lineNumbers: 'on',
            autoIndent: 'full',
            formatOnType: true,
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            tabSize: 4,
            insertSpaces: true,
            automaticLayout: true,
            padding: { top: 12, bottom: 12 },
          }}
        />
      </div>
    </div>
  )
}
