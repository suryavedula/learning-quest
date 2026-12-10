export type Tab = 'today' | 'map' | 'skills' | 'journal'
const TABS: [Tab, string][] = [['today', 'Today'], ['map', 'Map'], ['skills', 'Skills'], ['journal', 'Journal']]

export default function Nav({ tab, onTab }: { tab: Tab; onTab: (t: Tab) => void }) {
  return (
    <nav className="tabs">
      {TABS.map(([t, label]) => (
        <button key={t} aria-current={tab === t ? 'page' : undefined} onClick={() => onTab(t)}>{label}</button>
      ))}
    </nav>
  )
}
