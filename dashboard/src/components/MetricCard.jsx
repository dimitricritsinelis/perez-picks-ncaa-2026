export default function MetricCard({ label, value, sub, accent }) {
  return (
    <div className="bg-surface-raised border border-border rounded-lg p-5">
      <p className="text-xs text-text-muted uppercase tracking-wider mb-2">{label}</p>
      <p className={`text-2xl font-semibold font-mono ${accent ? 'text-accent' : 'text-text-primary'}`}>
        {value}
      </p>
      {sub && <p className="text-xs text-text-secondary mt-1">{sub}</p>}
    </div>
  )
}
