import chilling from '../assets/illustrations/chilling.svg'
import absurdCh1 from '../assets/illustrations/absurd-ch1-08.png'
import jumping from '../assets/illustrations/jumping.svg'
import unboxing from '../assets/illustrations/unboxing.svg'

interface Feature {
  label: string
  heading: string
  description: string
  illustration: string | null
  isAbsurd?: boolean
}

const features: Feature[] = [
  {
    label: 'Always watching',
    heading: 'A daemon, not a plugin.',
    description:
      'One command installs it. A background service distils your sessions into facts and episodes, so the heavy work never runs inside your agent or on its tokens. One more command, cc-brain doctor, tells you it is healthy.',
    illustration: chilling,
  },
  {
    label: 'Not a log dump',
    heading: 'Facts that stay true.',
    description:
      'Each new fact is checked against what is already known: add, update, supersede, or skip. Wrong ones get corrected, with history kept. A nightly sleep pass merges duplicates and shortens rambles without dropping a flag, path or port number.',
    illustration: absurdCh1,
    isAbsurd: true,
  },
  {
    label: 'The whole point',
    heading: 'New chat, full context.',
    description:
      'Your agent calls recall and timeline over MCP. In Pi, auto-recall adds the relevant facts before the model even starts. "What did I do yesterday?" finally has an answer. No copy-pasting, no "here\'s what I was working on."',
    illustration: jumping,
  },
  {
    label: 'Your model, your cost',
    heading: 'Bring the model you already pay for.',
    description:
      'Bring any model: cc-brain ships a pinned pi, so whatever pi can log in to works (OpenCode Go, Anthropic, OpenAI, Google, OpenRouter, Ollama). An ordered model chain falls back when one is out of credit or rate-limited. Search embeddings run locally on Ollama.',
    illustration: unboxing,
  },
]

function FeatureSection({
  feature,
  index,
}: {
  feature: Feature
  index: number
}) {
  const isEven = index % 2 === 0
  const bgClass = isEven ? 'bg-black' : 'bg-[#0a0a0a]'

  return (
    <section className={`${bgClass} py-20 px-6`}>
      <div
        className={`mx-auto max-w-4xl flex flex-col ${
          isEven ? 'md:flex-row' : 'md:flex-row-reverse'
        } items-center gap-12 md:gap-16`}
      >
        <div className="flex-1 min-w-0">
          <span className="font-mono text-[0.65rem] tracking-[0.2em] uppercase text-[#7d8fa8] font-medium">
            {feature.label}
          </span>
          <div className="w-8 h-px bg-[#7d8fa8] opacity-30 mt-4 mb-5" />
          <h2 className="font-mono text-xl md:text-2xl font-bold text-white mb-3 leading-tight">
            {feature.heading}
          </h2>
          <p className="font-mono text-sm text-[#7d8590] leading-relaxed max-w-md">
            {feature.description}
          </p>
        </div>

        {feature.illustration && (
          <div className="w-48 md:w-64 shrink-0 opacity-70">
            <img
              src={feature.illustration}
              alt=""
              className="w-full h-auto"
              style={{ filter: feature.isAbsurd ? 'invert(1)' : 'invert(1) grayscale(1) brightness(0.8) contrast(1.1)' }}
            />
          </div>
        )}
      </div>
    </section>
  )
}

export default function Features() {
  return (
    <>
      {features.map((feature, i) => (
        <FeatureSection key={feature.label} feature={feature} index={i} />
      ))}
    </>
  )
}
