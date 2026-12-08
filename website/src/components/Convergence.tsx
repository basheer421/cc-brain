const MONO = 'font-mono'

const rows = [
  { label: 'Learns from', items: ['Pi', 'Hermes', 'DeepSeek Harness'] },
  { label: 'Recall in', items: ['Claude Code', 'OpenCode', 'Pi', 'DeepSeek Harness', 'Hermes', 'any MCP client'] },
  { label: 'Thinks with', items: ['any model pi can log in to'] },
]

export default function Convergence() {
  return (
    <section className="bg-black py-20 px-6">
      <div className="mx-auto max-w-3xl text-center">
        <span className={`${MONO} text-[0.65rem] tracking-[0.2em] uppercase text-[#7d8fa8] font-medium`}>
          Learn once, recall anywhere
        </span>
        <div className="w-8 h-px bg-[#7d8fa8] opacity-30 mt-4 mb-5 mx-auto" />
        <h2 className={`${MONO} text-xl md:text-2xl font-bold text-white mb-3 leading-tight`}>
          Many agents. One memory.
        </h2>
        <p className={`${MONO} text-sm text-[#7d8590] leading-relaxed max-w-xl mx-auto mb-10`}>
          What one agent learned, every agent can recall.
        </p>

        <div className="space-y-5">
          {rows.map((r) => (
            <div key={r.label}>
              <div className={`${MONO} text-[10px] tracking-[0.2em] uppercase text-[#57606a] mb-2`}>{r.label}</div>
              <div className="flex flex-wrap justify-center gap-2">
                {r.items.map((i) => (
                  <span
                    key={i}
                    className={`${MONO} text-xs text-[#e6ecef] border border-[#1e1e1e] rounded-full px-3 py-1`}
                  >
                    {i}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>

        <p className={`${MONO} text-xs text-[#57606a] leading-relaxed max-w-lg mx-auto mt-10`}>
          Event-driven, no polling. Every answer is about 2 KB of ranked facts, not a page to read. A wrong
          fact is retired with <span className="text-[#7d8fa8]">correct()</span>, with its history kept.
        </p>
      </div>
    </section>
  )
}
