import { Route, Routes } from 'react-router-dom';
import Chat from '../pages/Chat';
import CheckIn from '../pages/CheckIn';
import Dashboard from '../pages/Dashboard';
import Habits from '../pages/Habits';
import Insights from '../pages/Insights';
import Journal from '../pages/Journal';
import Landing from '../pages/Landing';
import Login from '../pages/Login';
import NotFound from '../pages/NotFound';
import Settings from '../pages/Settings';
import Signup from '../pages/Signup';
import ProtectedRoute from './ProtectedRoute';

const PROTECTED_PAGES = [
  ['/dashboard', Dashboard],
  ['/checkin', CheckIn],
  ['/journal', Journal],
  ['/habits', Habits],
  ['/insights', Insights],
  ['/chat', Chat],
  ['/settings', Settings],
];

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />
      {PROTECTED_PAGES.map(([path, Page]) => (
        <Route
          key={path}
          path={path}
          element={
            <ProtectedRoute>
              <Page />
            </ProtectedRoute>
          }
        />
      ))}
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
