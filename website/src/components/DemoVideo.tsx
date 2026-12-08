import { useEffect, useRef } from 'react'

const MONO = 'font-mono'

/** Real DSH recording. Starts when scrolled into view or hovered, pauses when it leaves the screen. */
export default function DemoVideo() {
  const ref = useRef<HTMLVideoElement>(null)

  useEffect(() => {
    const v = ref.current
    if (!v) return
    const obs = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) v.play().catch(() => {})
        else v.pause()
      },
      { threshold: 0.6 },
    )
    obs.observe(v)
    return () => obs.disconnect()
  }, [])

  return (
    <section className="bg-black py-20 px-6">
      <div className="mx-auto max-w-3xl text-center">
        <span className={`${MONO} text-[0.65rem] tracking-[0.2em] uppercase text-[#7d8fa8] font-medium`}>
          See it work
        </span>
        <div className="w-8 h-px bg-[#7d8fa8] opacity-30 mt-4 mb-5 mx-auto" />
        <h2 className={`${MONO} text-xl md:text-2xl font-bold text-white mb-3 leading-tight`}>
          It remembers how you like things.
        </h2>
        <p className={`${MONO} text-sm text-[#7d8590] leading-relaxed max-w-xl mx-auto mb-10`}>
          Asked to write a client message "the way I like them", the agent calls recall, finds a preference
          from weeks ago (plain text, no Markdown) and follows it.
        </p>
        <video
          ref={ref}
          className="w-full rounded-xl border border-[#1e1e1e]"
          src="/dsh-recall-demo.mp4"
          poster="/dsh-recall-demo.jpg"
          muted
          loop
          playsInline
          preload="metadata"
          onMouseEnter={(e) => e.currentTarget.play().catch(() => {})}
        />
        <p className={`${MONO} text-[11px] text-[#57606a] mt-3`}>Real session in DeepSeek Harness. Thinking sped up 2.5×.</p>
        <p className={`${MONO} text-xs text-[#7d8590] mt-6`}>
          Like this harness setup? Check out my DSH plugins at{' '}
          <a
            href="https://plugins.bachir.me"
            className="text-[#7d8fa8] underline underline-offset-4 decoration-[#7d8fa8]/40 hover:text-white"
          >
            plugins.bachir.me
          </a>
        </p>
      </div>
    </section>
  )
}
