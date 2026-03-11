import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import AgentAnalytics from './pages/AgentAnalytics';
import JobSearch from './pages/JobSearch';
import Applications from './pages/Applications';

function App() {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/analytics" element={<AgentAnalytics />} />
          <Route path="/search" element={<JobSearch />} />
          <Route path="/applications" element={<Applications />} />
        </Routes>
      </Layout>
    </Router>
  );
}

export default App;
