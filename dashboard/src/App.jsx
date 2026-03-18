import { Routes, Route } from 'react-router-dom'
import { DataProvider } from './hooks/useData'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import Teams from './pages/Teams'
import TeamProfile from './pages/TeamProfile'
import Bracket from './pages/Bracket'
import Analytics from './pages/Analytics'
import AdvancedAnalytics from './pages/AdvancedAnalytics'
import Quality from './pages/Quality'

export default function App() {
  return (
    <DataProvider>
      <Layout>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/teams" element={<Teams />} />
          <Route path="/teams/:teamId" element={<TeamProfile />} />
          <Route path="/bracket" element={<Bracket />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/advanced" element={<AdvancedAnalytics />} />
          <Route path="/quality" element={<Quality />} />
        </Routes>
      </Layout>
    </DataProvider>
  )
}
