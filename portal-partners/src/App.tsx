import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Catalog from './pages/Catalog';
import Payments from './pages/Payments';
import Disputes from './pages/Disputes';
import Schedules from './pages/Schedules';
import Support from './pages/Support';
import Deck from './pages/Deck';
import Mirror from './pages/Mirror';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Deck full-screen: fuera del Layout del portal */}
        <Route path="/deck" element={<Deck />} />
        {/* Mirror: lo que Recall proyecta al Meet; polling a view-state server */}
        <Route path="/mirror" element={<Mirror />} />

        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="catalog" element={<Catalog />} />
          <Route path="payments" element={<Payments />} />
          <Route path="disputes" element={<Disputes />} />
          <Route path="schedules" element={<Schedules />} />
          <Route path="support" element={<Support />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
